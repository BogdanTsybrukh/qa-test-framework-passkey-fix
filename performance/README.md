# Performance Testing Harness

This folder contains a self-contained performance testing harness for exercising the
Opaque workflow dataplane with k6. It is intentionally separated from the main QA
tests so that performance and load experiments can be run independently.

## Components

- **Python adapter (`python/adapter_server.py`)** – Thin FastAPI microservice that
  wraps the Opaque Python SDK. It reads credentials from `.env`, invokes the
  configured workflow, and returns latency metrics for each request.
- **k6 scenarios (`k6/*.test.js`)** – Load scripts that exercise the adapter with
  different prompt sizes and concurrency levels.
- **Prompts & configuration** – `.env.example` documents the required secrets
  (`OPAQUE_API_KEY`, `OPAQUE_WORKFLOW_UUID`, `OPAQUE_DATAPLANE_DOMAIN`, `OPAQUE_REST_URL`)
  needed by the adapter.

A high-level architecture o# Performance Testing Harness

This folder contains a self-contained performance testing harness for exercising the
Opaque workflow dataplane with k6. It is intentionally separated from the main QA
tests so that performance and load experiments can be run independently.

## Components

- **Python adapter (`python/adapter_server.py`)** – Thin FastAPI microservice that
  wraps the Opaque Python SDK. It reads credentials from `.env`, invokes the
  configured workflow, and returns latency metrics for each request.
- **k6 scenarios (`k6/*.test.js`)** – Load scripts that exercise the adapter with
  different prompt sizes and concurrency levels.
- **Prompts & configuration** – `.env.example` documents the required secrets
  (`OPAQUE_API_KEY`, `OPAQUE_WORKFLOW_UUID`, `OPAQUE_DATAPLANE_DOMAIN`, `OPAQUE_REST_URL`)
  needed by the adapter.

A high-level architecture overview is available in `ARCHITECTURE.md`.

## Prerequisites

- Python 3.13 (matching the project toolchain)
- Node.js (for installing k6 if not already available)
- [k6](https://k6.io/docs/get-started/installation/) CLI on the execution host
- Access credentials for the target OTCB environment

## Setup

```bash
# Copy secrets and fill in values for your sandbox
cp performance/.env.example performance/.env

# Create a dedicated virtual environment for the adapter
python -m venv .venv-perf
source .venv-perf/bin/activate
pip install -r performance/python/requirements.txt
```

The requirements file installs the FastAPI adapter plus the Opaque SDK wheel located
under `sdk/`.

## Running the adapter

```bash
source performance/.env            # or export variables manually
source .venv-perf/bin/activate
uvicorn performance.python.adapter_server:app --host 0.0.0.0 --port 8000
```

Environment variables loaded from `.env`:

- `OPAQUE_API_KEY` – base64-encoded API key blob used by the SDK
- `OPAQUE_WORKFLOW_UUID` – UUID of the workflow to exercise
- `OPAQUE_DATAPLANE_DOMAIN` – dataplane domain, e.g. `otcb-sandbox.opaque-int.com`
- `OPAQUE_REST_URL` – REST entry point used to refresh tokens
- `OPAQUE_CLIENT_TIMEOUT_SECONDS` *(optional)* – request timeout override
- `OPAQUE_REQUEST_REPORT` *(optional)* – set to `true` to request attestation reports on every call (enables the report-generation header)
  - When enabled, the adapter returns `report_ok`/`report_error` for k6 checks.
  - Can be overridden per-call with the `request_report` payload field when running sampling tests.

To exercise the report-generation header on every request, set `OPAQUE_REQUEST_REPORT=true`
in `performance/.env` before starting the adapter. For mixed workloads, the
`request_report` payload field lets you turn the header on for selected calls.

The adapter exposes `POST /invoke` which accepts a JSON payload:

```json
{
  "prompt": "string",
  "request_report": false,
  "request_timeout_seconds": 90,
  "metadata": {"promptSize": 3000}
}
```

The response includes latency metadata and the raw workflow reply:

```json
{
  "latency_ms": 1234.5,
  "response": {...},
  "prompt_size": 3000
}
```

## Running k6 scenarios

### 1. Baseline latency sweep

```bash
k6 run performance/k6/latency.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZES=3000,10000,20000,30000 \
  --env PAYLOAD_MODE=redact   # use 'prompt' for LLM-style payloads \
  --env EXPECT_REPORT_OK=true # fail if attestation report creation fails
```

This test iterates through the configured prompt sizes (default: 3k–30k tokens)
and records round-trip latency metrics (`latency_ms`, success rate).

### 2. Concurrency/load sweep

```bash
k6 run performance/k6/load.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZE=3000 \
  --env CONCURRENCY_LEVELS=1,2,5,10,15,20,50 \
  --env PAYLOAD_MODE=redact \
  --env EXPECT_REPORT_OK=true \
  --env CHECKS_THRESHOLD="rate==1" \
  --env ABORT_ON_CHECK_FAIL=true  # stop when checks fail (e.g., report errors)
```

- `PROMPT_SIZE` defaults to `3000`. Override to test larger prompts.
- `CONCURRENCY_LEVELS` controls the stepwise virtual user counts per stage.

`PAYLOAD_MODE` controls the request shape sent to the adapter:

- `prompt` (default): `{ "prompt": "...", "metadata": {...} }` – use for LLM-style workflows.
- `redact`: `{ "redact": ["..."], "metadata": {...} }` – use for redaction workflows that require a `redact` field.
  `EXPECT_REPORT_OK` ensures k6 fails a check if attestation report creation fails (only meaningful when `OPAQUE_REQUEST_REPORT=true`).
  `CHECKS_THRESHOLD` lets you tighten the checks metric (e.g., `rate==1`), and `ABORT_ON_CHECK_FAIL` stops the run as soon as checks fall below the threshold.
  Report-specific metrics: `report_fail_count` and `report_ok_rate` are emitted when `EXPECT_REPORT_OK=true`, and errors are logged to the console with VU/iter info to help pinpoint when failures start.

### 3. Report header sampling

Toggle the attestation header on one out of every *N* requests to see how often
it can be enabled while keeping latency within your target window:

```bash
k6 run performance/k6/report-sampling.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZE=3000 \
  --env REPORT_EVERY_N=50 \   # try 50, 100, etc.
  --env CONCURRENCY_LEVELS=1,5,10,20 \
  --env PAYLOAD_MODE=redact \
  --env EXPECT_REPORT_OK=true
```

`report_request_rate` shows how many requests had the header enabled, and
latency/success metrics are tagged with `report=enabled|disabled` for easy
comparison against the baseline.

### 4. Smoke sanity check

Send a couple of requests to verify the adapter + workflow are reachable before longer runs:

```bash
k6 run performance/k6/smoke.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZE=3000 \
  --env ITERATIONS=2 \
  --env PAYLOAD_MODE=redact \
  --env EXPECT_REPORT_OK=true # fail if attestation report creation fails
```

All scripts export CSV-compatible metrics (`latency_ms`, `ttft_ms`,
`http_req_duration`) that can be consumed by Grafana or post-processing notebooks.

## Result Collection

By default k6 prints summary statistics (min/avg/max/p95/p99). Enable JSON output
for long-running studies:

```bash
k6 run performance/k6/load.test.js \
  --summary-export perf-summary.json \
  --out json=perf-timeseries.json
```

# Performance Testing Harness

This folder contains a self-contained performance testing harness for exercising the
Opaque workflow dataplane with k6. It is intentionally separated from the main QA
tests so that performance and load experiments can be run independently.

## Components

- **Python adapter (`python/adapter_server.py`)** – Thin FastAPI microservice that
  wraps the Opaque Python SDK. It reads credentials from `.env`, invokes the
  configured workflow, and returns latency metrics for each request.
- **k6 scenarios (`k6/*.test.js`)** – Load scripts that exercise the adapter with
  different prompt sizes and concurrency levels.
- **Prompts & configuration** – `.env.example` documents the required secrets
  (`OPAQUE_API_KEY`, `OPAQUE_WORKFLOW_UUID`, `OPAQUE_DATAPLANE_DOMAIN`, `OPAQUE_REST_URL`)
  needed by the adapter.

A high-level architecture overview is available in `ARCHITECTURE.md`.

## Prerequisites

- Python 3.13 (matching the project toolchain)
- Node.js (for installing k6 if not already available)
- [k6](https://k6.io/docs/get-started/installation/) CLI on the execution host
- Access credentials for the target OTCB environment

## Setup

```bash
# Copy secrets and fill in values for your sandbox
cp performance/.env.example performance/.env

# Create a dedicated virtual environment for the adapter
python -m venv .venv-perf
source .venv-perf/bin/activate
pip install -r performance/python/requirements.txt
```

The requirements file installs the FastAPI adapter plus the Opaque SDK wheel located
under `sdk/`.

## Running the adapter

```bash
source performance/.env            # or export variables manually
source .venv-perf/bin/activate
uvicorn performance.python.adapter_server:app --host 0.0.0.0 --port 8000
```

Environment variables loaded from `.env`:

- `OPAQUE_API_KEY` – base64-encoded API key blob used by the SDK
- `OPAQUE_WORKFLOW_UUID` – UUID of the workflow to exercise
- `OPAQUE_DATAPLANE_DOMAIN` – dataplane domain, e.g. `otcb-sandbox.opaque-int.com`
- `OPAQUE_REST_URL` – REST entry point used to refresh tokens
- `OPAQUE_CLIENT_TIMEOUT_SECONDS` *(optional)* – request timeout override
- `OPAQUE_REQUEST_REPORT` *(optional)* – set to `true` to request attestation reports on every call (enables the report-generation header)
  - When enabled, the adapter returns `report_ok`/`report_error` for k6 checks.
  - Can be overridden per-call with the `request_report` payload field when running sampling tests.

To exercise the report-generation header on every request, set `OPAQUE_REQUEST_REPORT=true`
in `performance/.env` before starting the adapter. For mixed workloads, the
`request_report` payload field lets you turn the header on for selected calls.

The adapter exposes `POST /invoke` which accepts a JSON payload:

```json
{
  "prompt": "string",
  "request_report": false,
  "request_timeout_seconds": 90,
  "metadata": {"promptSize": 3000}
}
```

The response includes latency metadata and the raw workflow reply:

```json
{
  "latency_ms": 1234.5,
  "response": {...},
  "prompt_size": 3000
}
```

## Running k6 scenarios

### 1. Baseline latency sweep

```bash
k6 run performance/k6/latency.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZES=3000,10000,20000,30000 \
  --env PAYLOAD_MODE=redact   # use 'prompt' for LLM-style payloads \
  --env EXPECT_REPORT_OK=true # fail if attestation report creation fails
```

This test iterates through the configured prompt sizes (default: 3k–30k tokens)
and records round-trip latency metrics (`latency_ms`, success rate).

### 2. Concurrency/load sweep

```bash
k6 run performance/k6/load.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZE=3000 \
  --env CONCURRENCY_LEVELS=1,2,5,10,15,20,50 \
  --env PAYLOAD_MODE=redact \
  --env EXPECT_REPORT_OK=true \
  --env CHECKS_THRESHOLD="rate==1" \
  --env ABORT_ON_CHECK_FAIL=true  # stop when checks fail (e.g., report errors)
```

- `PROMPT_SIZE` defaults to `3000`. Override to test larger prompts.
- `CONCURRENCY_LEVELS` controls the stepwise virtual user counts per stage.

`PAYLOAD_MODE` controls the request shape sent to the adapter:

- `prompt` (default): `{ "prompt": "...", "metadata": {...} }` – use for LLM-style workflows.
- `redact`: `{ "redact": ["..."], "metadata": {...} }` – use for redaction workflows that require a `redact` field.
  `EXPECT_REPORT_OK` ensures k6 fails a check if attestation report creation fails (only meaningful when `OPAQUE_REQUEST_REPORT=true`).
  `CHECKS_THRESHOLD` lets you tighten the checks metric (e.g., `rate==1`), and `ABORT_ON_CHECK_FAIL` stops the run as soon as checks fall below the threshold.
  Report-specific metrics: `report_fail_count` and `report_ok_rate` are emitted when `EXPECT_REPORT_OK=true`, and errors are logged to the console with VU/iter info to help pinpoint when failures start.

### 3. Report header sampling

Toggle the attestation header on one out of every *N* requests to see how often
it can be enabled while keeping latency within your target window:

```bash
k6 run performance/k6/report-sampling.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZE=3000 \
  --env REPORT_EVERY_N=50 \   # try 50, 100, etc.
  --env CONCURRENCY_LEVELS=1,5,10,20 \
  --env PAYLOAD_MODE=redact \
  --env EXPECT_REPORT_OK=true
```

`report_request_rate` shows how many requests had the header enabled, and
latency/success metrics are tagged with `report=enabled|disabled` for easy
comparison against the baseline.

### 4. Smoke sanity check

Send a couple of requests to verify the adapter + workflow are reachable before longer runs:

```bash
k6 run performance/k6/smoke.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZE=3000 \
  --env ITERATIONS=2 \
  --env PAYLOAD_MODE=redact \
  --env EXPECT_REPORT_OK=true # fail if attestation report creation fails
```

All scripts export CSV-compatible metrics (`latency_ms`, `ttft_ms`,
`http_req_duration`) that can be consumed by Grafana or post-processing notebooks.

## Result Collection

By default k6 prints summary statistics (min/avg/max/p95/p99). Enable JSON output
for long-running studies:

```bash
k6 run performance/k6/load.test.js \
  --summary-export perf-summary.json \
  --out json=perf-timeseries.json
```

These artefacts can be ingested into Grafana, PowerBI, or Python notebooks for
trend analysis. Combine them with VM-level telemetry (CPU, memory, NIC) to satisfy
the ServiceNow comparison objectives.

## Next Steps

- Plug k6 output into the existing redaction performance dashboards.
- Extend the adapter to stream tokens when the SDK exposes streaming APIs, enabling
  accurate time-to-first-token measurements.
- Automate test execution via GitHub Actions or Azure DevOps using environment-
  specific `.env` files and scheduled runs.

These artefacts can be ingested into Grafana, PowerBI, or Python notebooks for
trend analysis. Combine them with VM-level telemetry (CPU, memory, NIC) to satisfy
the ServiceNow comparison objectives.

## Next Steps

- Plug k6 output into the existing redaction performance dashboards.
- Extend the adapter to stream tokens when the SDK exposes streaming APIs, enabling
  accurate time-to-first-token measurements.
- Automate test execution via GitHub Actions or Azure DevOps using environment-
  specific `.env` files and scheduled runs.
  verview is available in `ARCHITECTURE.md`.

## Prerequisites

- Python 3.13 (matching the project toolchain)
- Node.js (for installing k6 if not already available)
- [k6](https://k6.io/docs/get-started/installation/) CLI on the execution host
- Access credentials for the target OTCB environment

## Setup

```bash
# Copy secrets and fill in values for your sandbox
cp performance/.env.example performance/.env

# Create a dedicated virtual environment for the adapter
python -m venv .venv-perf
source .venv-perf/bin/activate
pip install -r performance/python/requirements.txt
```

The requirements file installs the FastAPI adapter plus the Opaque SDK wheel located
under `sdk/`.

## Running the adapter

```bash
source performance/.env            # or export variables manually
source .venv-perf/bin/activate
uvicorn performance.python.adapter_server:app --host 0.0.0.0 --port 8000
```

Environment variables loaded from `.env`:

- `OPAQUE_API_KEY` – base64-encoded API key blob used by the SDK
- `OPAQUE_WORKFLOW_UUID` – UUID of the workflow to exercise
- `OPAQUE_DATAPLANE_DOMAIN` – dataplane domain, e.g. `otcb-sandbox.opaque-int.com`
- `OPAQUE_REST_URL` – REST entry point used to refresh tokens
- `OPAQUE_CLIENT_TIMEOUT_SECONDS` *(optional)* – request timeout override
- `OPAQUE_REQUEST_REPORT` *(optional)* – set to `true` to request attestation reports on every call (enables the report-generation header)
  - When enabled, the adapter returns `report_ok`/`report_error` for k6 checks.
  - Can be overridden per-call with the `request_report` payload field when running sampling tests.

To exercise the report-generation header on every request, set `OPAQUE_REQUEST_REPORT=true`
in `performance/.env` before starting the adapter. For mixed workloads, the
`request_report` payload field lets you turn the header on for selected calls.

The adapter exposes `POST /invoke` which accepts a JSON payload:

```json
{
  "prompt": "string",
  "request_report": false,
  "request_timeout_seconds": 90,
  "metadata": {"promptSize": 3000}
}
```

The response includes latency metadata and the raw workflow reply:

```json
{
  "latency_ms": 1234.5,
  "response": {...},
  "prompt_size": 3000
}
```

## Running k6 scenarios

### 1. Baseline latency sweep

```bash
k6 run performance/k6/latency.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZES=3000,10000,20000,30000 \
  --env PAYLOAD_MODE=redact   # use 'prompt' for LLM-style payloads \
  --env EXPECT_REPORT_OK=true # fail if attestation report creation fails
```

This test iterates through the configured prompt sizes (default: 3k–30k tokens)
and records round-trip latency metrics (`latency_ms`, success rate).

### 2. Concurrency/load sweep

```bash
k6 run performance/k6/load.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZE=3000 \
  --env CONCURRENCY_LEVELS=1,2,5,10,15,20,50 \
  --env PAYLOAD_MODE=redact \
  --env EXPECT_REPORT_OK=true \
  --env CHECKS_THRESHOLD="rate==1" \
  --env ABORT_ON_CHECK_FAIL=true  # stop when checks fail (e.g., report errors)
```

- `PROMPT_SIZE` defaults to `3000`. Override to test larger prompts.
- `CONCURRENCY_LEVELS` controls the stepwise virtual user counts per stage.

`PAYLOAD_MODE` controls the request shape sent to the adapter:

- `prompt` (default): `{ "prompt": "...", "metadata": {...} }` – use for LLM-style workflows.
- `redact`: `{ "redact": ["..."], "metadata": {...} }` – use for redaction workflows that require a `redact` field.
  `EXPECT_REPORT_OK` ensures k6 fails a check if attestation report creation fails (only meaningful when `OPAQUE_REQUEST_REPORT=true`).
  `CHECKS_THRESHOLD` lets you tighten the checks metric (e.g., `rate==1`), and `ABORT_ON_CHECK_FAIL` stops the run as soon as checks fall below the threshold.
  Report-specific metrics: `report_fail_count` and `report_ok_rate` are emitted when `EXPECT_REPORT_OK=true`, and errors are logged to the console with VU/iter info to help pinpoint when failures start.

### 3. Report header sampling

Toggle the attestation header on one out of every *N* requests to see how often
it can be enabled while keeping latency within your target window:

```bash
k6 run performance/k6/report-sampling.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZE=3000 \
  --env REPORT_EVERY_N=50 \   # try 50, 100, etc.
  --env CONCURRENCY_LEVELS=1,5,10,20 \
  --env PAYLOAD_MODE=redact \
  --env EXPECT_REPORT_OK=true
```

`report_request_rate` shows how many requests had the header enabled, and
latency/success metrics are tagged with `report=enabled|disabled` for easy
comparison against the baseline.

### 4. Smoke sanity check

Send a couple of requests to verify the adapter + workflow are reachable before longer runs:

```bash
k6 run performance/k6/smoke.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env PROMPT_SIZE=3000 \
  --env ITERATIONS=2 \
  --env PAYLOAD_MODE=redact \
  --env EXPECT_REPORT_OK=true # fail if attestation report creation fails
```

All scripts export CSV-compatible metrics (`latency_ms`, `ttft_ms`,
`http_req_duration`) that can be consumed by Grafana or post-processing notebooks.

## Result Collection

By default k6 prints summary statistics (min/avg/max/p95/p99). Enable JSON output
for long-running studies:

```bash
k6 run performance/k6/load.test.js \
  --summary-export perf-summary.json \
  --out json=perf-timeseries.json
```

These artefacts can be ingested into Grafana, PowerBI, or Python notebooks for
trend analysis. Combine them with VM-level telemetry (CPU, memory, NIC) to satisfy
the ServiceNow comparison objectives.

## Next Steps

- Plug k6 output into the existing redaction performance dashboards.
- Extend the adapter to stream tokens when the SDK exposes streaming APIs, enabling
  accurate time-to-first-token measurements.
- Automate test execution via GitHub Actions or Azure DevOps using environment-
  specific `.env` files and scheduled runs.
