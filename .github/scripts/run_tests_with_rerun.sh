#!/usr/bin/env bash
set +e

# Configuration
PYTEST_MARKER="${PYTEST_MARKER:-sanity}"
PYTEST_WORKERS="${PYTEST_WORKERS:-logical}"
ALLURE_DIR="${ALLURE_DIR:-./reports/allure}"
ALLURE_TEMP="$(mktemp -d "${ALLURE_DIR}_temp.XXXXXX")"

RERUN_ENABLED="${RERUN_ENABLED:-true}"
MAX_FAILURES_FOR_RERUN="${MAX_FAILURES_FOR_RERUN:-5}"
MAX_RERUNS="${MAX_RERUNS:-1}"
RERUN_DELAY="${RERUN_DELAY:-5}"

echo "▶️  Running initial test suite..."
echo "   - Marker: $PYTEST_MARKER"
echo "   - Workers: $PYTEST_WORKERS"
echo "   - Rerun enabled: $RERUN_ENABLED"
echo ""

# Clean up old results
rm -rf "$ALLURE_DIR"

# Phase 1: Run full suite to temporary Allure directory
uv run pytest -m "$PYTEST_MARKER" -n "$PYTEST_WORKERS" \
	--dist=loadscope \
	--alluredir="$ALLURE_TEMP" \
	-v --tb=short 2>&1 | tee pytest_output.log
INITIAL_EXIT_CODE=${PIPESTATUS[0]}

# Count failures + errors using pytest summary line to avoid double-counting
if command -v rg >/dev/null 2>&1; then
	SUMMARY_LINE=$(rg -n "====+ .* in .* ====" pytest_output.log | tail -n1 || true)
else
	SUMMARY_LINE=$(grep -n -E "====+ .* in .* ====" pytest_output.log | tail -n1 || true)
fi
FAILED_OR_ERROR_COUNT=""
if [ -n "$SUMMARY_LINE" ]; then
	failed_count=$(echo "$SUMMARY_LINE" | grep -oE '[0-9]+ failed' | head -n1 | grep -oE '[0-9]+' || echo "0")
	error_count=$(echo "$SUMMARY_LINE" | grep -oE '[0-9]+ errors?' | head -n1 | grep -oE '[0-9]+' || echo "0")
	FAILED_OR_ERROR_COUNT=$((failed_count + error_count))
fi
# Fallback if summary line parsing fails
if [ -z "$FAILED_OR_ERROR_COUNT" ]; then
	FAILED_OR_ERROR_COUNT=$(grep -E " (FAILED|ERROR) " -c pytest_output.log || echo "0")
fi
echo ""
echo "📊 Failed/Error tests count: $FAILED_OR_ERROR_COUNT"

# If everything passed, just move temp to final
if [ "$INITIAL_EXIT_CODE" -eq 0 ]; then
	echo ""
	echo "✅ All tests passed on first run!"
	mv "$ALLURE_TEMP" "$ALLURE_DIR"
	exit 0
fi

# Check if rerun is disabled
if [ "$RERUN_ENABLED" != "true" ]; then
	echo ""
	echo "🚫 Rerun is disabled. Failing workflow."
	mv "$ALLURE_TEMP" "$ALLURE_DIR"
	exit 1
fi

# Check if too many failures
if [ "$FAILED_OR_ERROR_COUNT" -ge "$MAX_FAILURES_FOR_RERUN" ]; then
	echo ""
	echo "❌ Too many failures ($FAILED_OR_ERROR_COUNT >= $MAX_FAILURES_FOR_RERUN)."
	echo "💡 Skipping smart rerun - likely a systemic issue."
	mv "$ALLURE_TEMP" "$ALLURE_DIR"
	exit 1
fi

echo ""
echo "🔄 Smart rerun enabled: rerunning $FAILED_OR_ERROR_COUNT failed test(s)..."
echo "   - Max reruns per test: $MAX_RERUNS"
echo "   - Delay between reruns: ${RERUN_DELAY}s"
echo ""

# Phase 2: Rerun only failed tests to final Allure directory
mkdir -p "$ALLURE_DIR"

uv run pytest -m "$PYTEST_MARKER" -n "$PYTEST_WORKERS" \
	--dist=loadscope \
	--alluredir="$ALLURE_DIR" \
	--lf \
	--reruns "$MAX_RERUNS" --reruns-delay "$RERUN_DELAY" \
	-v --tb=short
RERUN_EXIT_CODE=$?

# Merge: Copy passing test results from temp to final
# (This ensures all tests appear in the final report)
echo ""
echo "📋 Merging passing test results into final report..."

# Copy all result files from temp that don't exist in final
# (i.e., the tests that passed first time and weren't rerun)
for result_file in "$ALLURE_TEMP"/*-result.json; do
	if [ -f "$result_file" ]; then
		filename=$(basename "$result_file")
		if [ ! -f "$ALLURE_DIR/$filename" ]; then
			cp "$result_file" "$ALLURE_DIR/"
		fi
	fi
done

# Also copy attachments for those passing tests
for attachment in "$ALLURE_TEMP"/*-attachment.*; do
	if [ -f "$attachment" ]; then
		filename=$(basename "$attachment")
		if [ ! -f "$ALLURE_DIR/$filename" ]; then
			cp "$attachment" "$ALLURE_DIR/" 2>/dev/null || true
		fi
	fi
done

# Clean up temp directory
rm -rf "$ALLURE_TEMP"

echo ""
if [ "$RERUN_EXIT_CODE" -eq 0 ]; then
	echo "✅ All previously failed tests passed on smart rerun!"
	exit 0
else
	echo "❌ Some tests still failing after smart rerun"
	exit 1
fi
