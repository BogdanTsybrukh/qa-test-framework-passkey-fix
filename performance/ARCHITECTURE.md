# Performance Testing Architecture

This document outlines the proposed architecture for exercising Llama 3.2 (3B)
serving performance on the OTCB single-node environment using the k6 load tool
and the Opaque Python SDK.

## Overview

```
┌────────────────────┐          ┌──────────────────────┐
│  k6 Load Generator │  HTTP    │  Python Adapter API  │
│  (latency + load)  │─────────▶│  (FastAPI + SDK)     │
└────────────────────┘          └─────────┬────────────┘
                                            │
                                            │Opaque SDK submit()
                                            ▼
                                  ┌──────────────────────┐
                                  │  Opaque Dataplane    │
                                  │  (OTCB 1-node env)   │
                                  └──────────────────────┘
```

1. **k6** drives configurable workloads (prompt sizes & concurrency) against the
   adapter via HTTP.
1. The **Python adapter** is a thin FastAPI service that loads secrets from
   `.env`, initialises `opaque.workflow.WorkflowService`, and submits prompts.
1. The **Opaque dataplane** executes the workflow and returns LLM completions.
1. Responses are timed in the adapter and forwarded back to k6, which aggregates
   latency/throughput/error metrics.

## Environments & Secrets

| Variable | Description |
|--------------------------|-----------------------------------------------------------|
| `OPAQUE_API_KEY` | Base64-encoded token bundle used by the SDK |
| `OPAQUE_WORKFLOW_UUID` | UUID of the target workflow |
| `OPAQUE_DATAPLANE_DOMAIN`| Dataplane domain, e.g. `otcb-sandbox.opaque-int.com` |
| `OPAQUE_REST_URL` | REST base URL for token refresh, e.g. `https://api...` |
| `OPAQUE_CLIENT_TIMEOUT_SECONDS` | Optional override for slow prompts |

All secrets live in `performance/.env` (never committed) and are loaded by
`python-dotenv` during adapter startup.

## Adapter Responsibilities

- Build the Opaque SDK client once at start-up (UUID/keys sourced from `.env`).
- Expose `POST /invoke` accepting `{ prompt, request_timeout_seconds, metadata }`.
- Measure and return:
  - `latency_ms` (round-trip)
  - `prompt_size` (hint for aggregation)
  - Raw workflow payload for auditing (optional redaction may be added later).
- Handle transient SDK failures with structured HTTP error responses to k6.
- Keep the code dependency-light; only FastAPI, uvicorn, python-dotenv, and the
  Opaque wheel are required.

## k6 Scenarios

| Script | Purpose |
|-------------------------|-------------------------------------------------------------|
| `latency.test.js` | Serial sweep across prompt sizes (3k, 10k, 20k, 30k tokens) |
| `load.test.js` | Step-load campaign for 3000-token prompts (1 → 200 VUs) |

Each script publishes:

- Trend metrics (`latency_ms`, `ttft_ms` placeholder)
- Rates for success/error tracking
- Optional JSON time series through `--out json=...`

### Prompt Generation

Prompts are generated on-the-fly by repeating structured template text to reach
approximate token counts. The template includes:

1. System prompt section
1. Task prompt
1. Task-specific payload (ingested from ServiceNow/Jira task text when provided)

The generator resides inside the k6 scripts and can be replaced with recorded
prompts once available.

## Execution Models

| Test Type | Settings |
|-------------------|------------------------------------------------------------------|
| Baseline latency | `vus:1`, `iterations = len(prompt_sizes)` |
| Load sweep | Staged VUs: 1,2,5,10,15,20,50,100,200 (default), 60s per stage |
| Stress | Extend stages beyond 200 VUs, or increase prompt sizes (20–30k) |

All tests run from the Azure VM colocated with ServiceNow perf agents to minimise
network variance. CPU/memory/NIC telemetry should be collected in parallel using
Azure Monitor or telegraf.

## Outputs & Reporting

Artifacts produced per run:

1. `perf-summary.json` – aggregated percentiles & error rates
1. `perf-timeseries.json` – detailed per-iteration data for plotting
1. Adapter access logs (uvicorn) with request IDs and workflow UUIDs
1. Optional Grafana dashboard fed by the JSON output

The analysis report should highlight:

- Latency trends vs. prompt size (3k–30k tokens)
- Throughput and saturation points per concurrency level
- Error modes (timeouts, SDK errors, HTTP status)
- Resource consumption snapshots compared to ServiceNow baseline

## Extensibility Considerations

- Add streaming support to capture accurate time-to-first-token metrics once the
  SDK exposes streaming APIs.
- Parameterise concurrency/prompt sizes through external JSON to enable scheduled
  jobs.
- Integrate with CI pipelines (GitHub Actions/Azure DevOps) to run nightly smoke
  perf tests using reduced load.
