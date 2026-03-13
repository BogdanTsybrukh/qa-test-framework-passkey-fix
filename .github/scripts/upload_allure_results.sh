#!/usr/bin/env bash
set -euo pipefail

# Configuration
ALLURE_RESULTS_DIR=${ALLURE_RESULTS_DIR:-./reports/allure}
ALLURE_SERVICE_URL=${ALLURE_SERVICE_URL:-https://allure-api.tail7029ca.ts.net/allure-docker-service}
ALLURE_PROJECT_ID=${ALLURE_PROJECT_ID:-}
ALLURE_BATCH_SIZE=${ALLURE_BATCH_SIZE:-100}
ALLURE_CREDENTIALS_FILE=${ALLURE_CREDENTIALS_FILE:-.github/secrets/allure_cred.yaml}

# Validation
if [[ -z $ALLURE_PROJECT_ID ]]; then
	echo "ERROR: ALLURE_PROJECT_ID is required" >&2
	exit 1
fi

if [[ ! -d $ALLURE_RESULTS_DIR ]]; then
	echo "ERROR: Allure results directory '$ALLURE_RESULTS_DIR' not found" >&2
	exit 1
fi

# Check required commands
if ! command -v sops >/dev/null 2>&1; then
	echo "ERROR: sops is required to decrypt Allure credentials" >&2
	exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
	echo "ERROR: python3 is required" >&2
	exit 1
fi

# Decrypt credentials
echo "Decrypting Allure credentials..."
decrypt_output=$(sops --decrypt "$ALLURE_CREDENTIALS_FILE") || {
	echo "ERROR: Failed to decrypt Allure credentials" >&2
	exit 1
}

ALLURE_USERNAME=$(printf '%s\n' "$decrypt_output" | awk -F': ' '/^user:/ {print $2}' | tr -d '\r')
ALLURE_PASSWORD=$(printf '%s\n' "$decrypt_output" | awk -F': ' '/^pass:/ {print $2}' | tr -d '\r')

if [[ -z $ALLURE_USERNAME || -z $ALLURE_PASSWORD ]]; then
	echo "ERROR: Missing Allure username or password" >&2
	exit 1
fi

# Prepare login payload
login_payload=$(
	cat <<EOF
{
  "username": "$ALLURE_USERNAME",
  "password": "$ALLURE_PASSWORD"
}
EOF
)

# Setup temp files and cleanup
tmp_headers=$(mktemp)
tmp_body=$(mktemp)
cleanup() {
	rm -f "$tmp_headers" "$tmp_body"
}
trap cleanup EXIT

# Login to Allure service
echo "Logging in to Allure service..."
login_status=$(curl -sS -w "%{http_code}" -D "$tmp_headers" -o "$tmp_body" \
	-X POST "$ALLURE_SERVICE_URL/login" \
	-H 'accept: */*' \
	-H 'Content-Type: application/json' \
	-d "$login_payload")

if [[ $login_status != "200" ]]; then
	echo "ERROR: Failed to login to Allure service (HTTP $login_status)" >&2
	cat "$tmp_body" >&2
	exit 1
fi

# Extract access token
ACCESS_TOKEN=$(
	python3 - "$tmp_body" <<'PY'
import json, sys
body_path = sys.argv[1]
try:
    with open(body_path, 'r', encoding='utf-8') as fh:
        data = json.load(fh)
    print(data['data']['access_token'])
except (KeyError, json.JSONDecodeError) as e:
    print(f"ERROR: Failed to parse access token: {e}", file=sys.stderr)
    sys.exit(1)
PY
)

if [[ -z $ACCESS_TOKEN ]]; then
	echo "ERROR: Missing access token in response" >&2
	exit 1
fi

# Extract cookies
ACCESS_COOKIE=$(grep -i 'access_token_cookie=' "$tmp_headers" | head -n1 | sed -n 's/.*access_token_cookie=\([^;]*\).*/\1/p')
CSRF_COOKIE=$(grep -i 'csrf_access_token=' "$tmp_headers" | head -n1 | sed -n 's/.*csrf_access_token=\([^;]*\).*/\1/p')

if [[ -z $ACCESS_COOKIE || -z $CSRF_COOKIE ]]; then
	echo "ERROR: Failed to parse authentication cookies" >&2
	exit 1
fi

echo "Successfully authenticated with Allure service"

# Function to send a batch of files
send_batch() {
	local batch_files=("$@")
	[[ ${#batch_files[@]} -gt 0 ]] || return 0

	echo "  Processing ${#batch_files[@]} files..."

	# Build JSON payload with base64-encoded file contents
	payload=$(
		python3 - "${batch_files[@]}" <<'PY'
import base64
import json
import os
import sys

files = sys.argv[1:]
results = []
total_size = 0

for path in files:
    if not os.path.exists(path):
        print(f"ERROR: File not found: {path}", file=sys.stderr)
        sys.exit(1)

    file_size = os.path.getsize(path)

    try:
        with open(path, 'rb') as fh:
            content = fh.read()

        # Skip empty files
        if len(content) == 0:
            print(f"WARNING: Skipping empty file: {os.path.basename(path)}", file=sys.stderr)
            continue

        # Encode file content
        encoded = base64.b64encode(content).decode('ascii')

        results.append({
            'file_name': os.path.basename(path),
            'content_base64': encoded,
        })

        total_size += file_size

    except Exception as e:
        print(f"ERROR: Failed to process {path}: {e}", file=sys.stderr)
        sys.exit(1)

if not results:
    print("ERROR: No valid files to upload in batch", file=sys.stderr)
    sys.exit(1)

print(f"  Encoded {len(results)} files ({total_size} bytes)", file=sys.stderr)
print(json.dumps({'results': results}))
PY
	) || {
		echo "ERROR: Failed to build payload for batch" >&2
		return 1
	}

	# Write payload to temp file
	payload_file=$(mktemp)
	printf '%s' "$payload" >"$payload_file"

	# Get payload size for logging
	payload_size=$(wc -c <"$payload_file")
	echo "  Uploading payload (${payload_size} bytes)..."

	# Send batch to Allure service
	send_url="$ALLURE_SERVICE_URL/send-results?project_id=$ALLURE_PROJECT_ID&force_project_creation=true"
	response_tmp=$(mktemp)

	status=$(curl -sS -w "%{http_code}" -o "$response_tmp" \
		-X POST "$send_url" \
		-H 'accept: */*' \
		-H "Content-Type: application/json" \
		-H "Authorization: Bearer $ACCESS_TOKEN" \
		-H "X-CSRF-TOKEN: $CSRF_COOKIE" \
		-H "Cookie: access_token_cookie=$ACCESS_COOKIE; csrf_access_token=$CSRF_COOKIE" \
		-d "@$payload_file")

	if [[ $status != "200" ]]; then
		echo "ERROR: Failed to upload batch (HTTP $status)" >&2
		echo "Response body:" >&2
		cat "$response_tmp" >&2
		echo "" >&2
		echo "Files in failed batch:" >&2
		printf '  - %s\n' "$@" >&2
		rm -f "$response_tmp" "$payload_file"
		exit 1
	fi

	rm -f "$response_tmp" "$payload_file"
	echo "  Batch uploaded successfully"
}

# Find all files to upload
echo "Scanning for Allure result files..."
mapfile -t files_to_send < <(find "$ALLURE_RESULTS_DIR" -maxdepth 1 -type f -print | sort)

if [[ ${#files_to_send[@]} -eq 0 ]]; then
	echo "ERROR: No Allure result files found to upload" >&2
	exit 1
fi

echo "Found ${#files_to_send[@]} files to upload"

# Upload files in batches
batch=()
batch_num=1
total_batches=$(((${#files_to_send[@]} + ALLURE_BATCH_SIZE - 1) / ALLURE_BATCH_SIZE))

for file in "${files_to_send[@]}"; do
	batch+=("$file")

	if [[ ${#batch[@]} -ge $ALLURE_BATCH_SIZE ]]; then
		echo "Uploading batch $batch_num of $total_batches (${#batch[@]} files)..."
		send_batch "${batch[@]}"
		batch=()
		((batch_num++))
	fi
done

# Upload remaining files
if [[ ${#batch[@]} -gt 0 ]]; then
	echo "Uploading final batch $batch_num of $total_batches (${#batch[@]} files)..."
	send_batch "${batch[@]}"
fi

echo "All Allure results uploaded to project '$ALLURE_PROJECT_ID'"

# Generate report
echo "Generating Allure report..."
generate_url="$ALLURE_SERVICE_URL/generate-report?project_id=$ALLURE_PROJECT_ID"
generate_tmp=$(mktemp)

generate_status=$(curl -sS -w "%{http_code}" -o "$generate_tmp" \
	-X GET "$generate_url" \
	-H 'accept: */*' \
	-H "Authorization: Bearer $ACCESS_TOKEN" \
	-H "X-CSRF-TOKEN: $CSRF_COOKIE" \
	-H "Cookie: access_token_cookie=$ACCESS_COOKIE; csrf_access_token=$CSRF_COOKIE")

if [[ $generate_status != "200" ]]; then
	echo "ERROR: Failed to generate Allure report (HTTP $generate_status)" >&2
	cat "$generate_tmp" >&2
	rm -f "$generate_tmp"
	exit 1
fi

# Extract report URL
ALLURE_REPORT_URL=$(
	python3 - "$generate_tmp" <<'PY'
import json, sys
try:
    with open(sys.argv[1], 'r', encoding='utf-8') as fh:
        data = json.load(fh)
    print(data['data']['report_url'])
except (KeyError, json.JSONDecodeError) as e:
    print(f"ERROR: Failed to parse report URL: {e}", file=sys.stderr)
    sys.exit(1)
PY
)

rm -f "$generate_tmp"

if [[ -z $ALLURE_REPORT_URL ]]; then
	echo "ERROR: Report URL missing from Allure response" >&2
	exit 1
fi

echo ""
echo "============================================"
echo "Allure report generated successfully!"
echo "Report URL: $ALLURE_REPORT_URL"
echo "============================================"

# Export to GitHub Actions environment if available
if [[ -n ${GITHUB_ENV:-} ]]; then
	echo "ALLURE_CENTRAL_REPORT_URL=$ALLURE_REPORT_URL" >>"$GITHUB_ENV"
fi
