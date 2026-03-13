# SCBX Workflow Performance Harness (Release 2.6.1)

This README is a **SCBX-focused** runbook for performance testing the four workflow packs (A–D) with LLM-as-judge.
It is designed to let you **pick a workflow pack**, **run smoke/baseline/load**, and **track correctness and latency**.

## What's new vs the base harness

- **Case-file driven tests**: prompts + expected answer criteria live in `performance/cases/*.json`.
- **Per-request workflow UUID**: `workflow_uuid` can be sent per case (no adapter restart required).
- **Judge overrides**: optional criteria and evaluation steps can be set in case files.

______________________________________________________________________

## 1) Required setup

### 1.1 Adapter env (.env)

Create `performance/.env` with at least:

- `OPAQUE_API_KEY`
- `OPAQUE_DATAPLANE_DOMAIN`
- `OPAQUE_REST_URL`
- `OPAQUE_WORKFLOW_UUID` (optional default if you don't pass per-case UUIDs)
- `OPAQUE_CLIENT_TIMEOUT_SECONDS` (recommended: 90–120)
- `OPAQUE_REQUEST_REPORT` (optional, default false)

### 1.2 Judge model (DeepEval)

Set the judge model name with:

- `DEEPEVAL_MODEL` (example: `gpt-4.1`)

Optional: capture judge failures to a JSONL file (one line per failure):

- `JUDGE_FAILURE_LOG_PATH` (example: `performance/judge-failures.jsonl`)

If enabled, each failed judge result is appended as JSON with:
`case_id`, `pack`, `iteration`, `score`, `threshold`, `reason`, `input`, `expected_output`, `actual_output`.

### 1.3 Workflow UUIDs (per pack)

Export per-workflow UUIDs once per shell session:

```bash
export WF1_WORKFLOW_UUID="<uuid-for-wf1>"
export WF2_WORKFLOW_UUID="<uuid-for-wf2>"
export WF3_WORKFLOW_UUID="<uuid-for-wf3>"
export WF4_WORKFLOW_UUID="<uuid-for-wf4>"
```

The case files default to `workflow_uuid_env`, so you don't need to edit JSON for UUIDs.

______________________________________________________________________

## 2) Case files (what to edit)

Each pack has a case file in `performance/cases/`:

- `cases/pack-a.json` (WF1 Basic HR Assistant)
- `cases/pack-b.json` (WF2 HR Analytics Dashboard)
- `cases/pack-c.json` (WF3 Onboarding Checker)
- `cases/pack-d.json` (WF4 Self-Service + RBAC)

**Edit these fields per case:**

- `prompt` – the exact question to ask
- `expected_output` – expected fields/constraints for LLM-as-judge
- `response_path` (defaults section) – how to extract the answer from the workflow response

Example shape:

```json
{
  "defaults": {
    "workflow_uuid_env": "WF1_WORKFLOW_UUID",
    "response_path": "response",
    "judge": {
      "enabled": true,
      "threshold": 0.7,
      "criteria": "Judge whether the output matches expected_output."
    }
  },
  "cases": [
    {
      "id": "WF1-01",
      "prompt": "How many vacation days does John Doe have?",
      "expected_output": "Must reference John Doe and include vacation_leave_balance_approved."
    }
  ]
}
```

### Response extraction

`response_path` is a dot path into the adapter response's `response` field.
If unsure, start with `"response"` and tighten later (e.g., `"response.output"`).

______________________________________________________________________

## 3) Start the adapter

```bash
source performance/.env
source .venv-perf/bin/activate
uvicorn performance.python.adapter_server:app --host 0.0.0.0 --port 8000
```

Endpoints:

- `POST /invoke`
- `POST /judge`

______________________________________________________________________

## 4) Run scenarios

All runs below use `k6/workflow.test.js` and a pack file.

### 4.1 Smoke (Phase 0)

```bash
k6 run performance/k6/workflow.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env CASES_FILE=../cases/pack-a.json \
  --env SCENARIO=smoke \
  --env SMOKE_ITERATIONS=2
```

### 4.2 Baseline (Phase 1)

```bash
k6 run performance/k6/workflow.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env CASES_FILE=../cases/pack-a.json \
  --env SCENARIO=baseline \
  --env BASELINE_REPEAT=1
```

### 4.3 Load sweep (Phase 2)

```bash
k6 run performance/k6/workflow.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env CASES_FILE=../cases/pack-a.json \
  --env SCENARIO=load \
  --env CONCURRENCY_LEVELS=1,2,5,10,20 \
  --env STAGE_DURATION_SECONDS=120 \
  --env JUDGE_EVERY_N=5
```

To log judge failures, set this in the adapter environment before running k6:

```bash
export JUDGE_FAILURE_LOG_PATH=performance/judge-failures.jsonl
```

### 4.4 Report sampling (optional)

```bash
k6 run performance/k6/workflow.test.js \
  --env ADAPTER_BASE_URL=http://localhost:8000 \
  --env CASES_FILE=../cases/pack-a.json \
  --env SCENARIO=load \
  --env CONCURRENCY_LEVELS=1,2,5,10,20 \
  --env STAGE_DURATION_SECONDS=420 \
  --env REPORT_EVERY_N=50 \
  --env EXPECT_REPORT_OK=true
```

______________________________________________________________________

## 5) Filtering cases

Use `CASE_IDS` or `CASE_TAGS` to run subsets:

```bash
# Only run WF1-01 and WF1-04
--env CASE_IDS=WF1-01,WF1-04

# Only run RBAC cases
--env CASE_TAGS=rbac
```

______________________________________________________________________

## 6) Metrics emitted

- `latency_ms` (p50/p95/p99)
- `success_rate`
- `error_count`
- `judge_pass_rate`
- `judge_score`
- `report_ok_rate` / `report_fail_count` (when enabled)

______________________________________________________________________

## 7) Notes for SCBX packs

- **Pack A (WF1)**: set `WF1_WORKFLOW_UUID` and ensure the MCP directory + timeoff/claims DBs are reachable.
- **Pack B (WF2)**: validate numeric CASTs in workflow SQL to avoid string aggregation errors.
- **Pack C (WF3)**: batch case `WF3-03` can be heavier; consider higher timeouts.
- **Pack D (WF4)**: RBAC is sensitive to execution_context; confirm identity setup before load.

______________________________________________________________________

## 8) Result artifacts

```bash
k6 run performance/k6/workflow.test.js \
  --summary-export perf-summary.json \
  --out json=perf-timeseries.json
```

Attach summary and any judge failure samples to Notion as specified in your runbook.
