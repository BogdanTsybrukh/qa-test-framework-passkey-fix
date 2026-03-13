"""FastAPI adapter that exposes the Opaque SDK to k6 load tests."""

import json
import logging
import os
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, model_validator

from .opaque_client import OpaqueSDKClient

logger = logging.getLogger(__name__)

# Load environment variables from performance/.env for both invoke and judge flows.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

GEvalType: Any | None = None
LLMTestCaseType: Any | None = None
LLMTestCaseParamsType: Any | None = None

try:
    from deepeval.metrics import GEval as ImportedGEval
    from deepeval.test_case import (
        LLMTestCase as ImportedLLMTestCase,
        LLMTestCaseParams as ImportedLLMTestCaseParams,
    )

    GEvalType = ImportedGEval
    LLMTestCaseType = ImportedLLMTestCase
    LLMTestCaseParamsType = ImportedLLMTestCaseParams
    _DEEPEVAL_AVAILABLE = True
except Exception:  # pragma: no cover - optional dependency
    _DEEPEVAL_AVAILABLE = False


class InvokeRequest(BaseModel):
    prompt: str | None = Field(
        default=None,
        description="Prompt text to send to the workflow.",
    )
    workflow_uuid: str | None = Field(
        default=None,
        description="Override workflow UUID for this invocation.",
    )
    request_report: bool | None = Field(
        default=None,
        description=(
            "Override the adapter default for requesting attestation reports. "
            "When unset, the adapter uses the OPAQUE_REQUEST_REPORT setting."
        ),
    )
    redact: list[str] | None = Field(
        default=None,
        description="Redaction input to send to the workflow.",
    )
    request_timeout_seconds: int | None = Field(
        None,
        description="Optional timeout override for long prompts.",
    )
    metadata: dict[str, Any] | None = Field(
        default=None,
        description="Arbitrary metadata to forward to the workflow.",
    )

    @model_validator(mode="after")
    def validate_input(self) -> InvokeRequest:
        if self.prompt is None and (self.redact is None or len(self.redact) == 0):
            msg = "Either prompt or redact must be provided"
            raise ValueError(msg)
        return self


class InvokeResponse(BaseModel):
    latency_ms: float
    prompt_length: int
    response: dict[str, Any]
    report_ok: bool | None = Field(
        default=None,
        description="Whether attestation report creation succeeded (only set when request_report is true).",
    )
    report_error: str | None = Field(
        default=None,
        description="Error message if attestation report creation failed.",
    )


class JudgeRequest(BaseModel):
    input: str = Field(description="User input or prompt text.")
    expected_output: str = Field(description="Expected answer for the judge to compare against.")
    actual_output: str = Field(description="Model output to evaluate.")
    case_id: str | None = Field(
        default=None,
        description="Optional case identifier for logging.",
    )
    pack: str | None = Field(
        default=None,
        description="Optional pack identifier for logging.",
    )
    iteration: int | None = Field(
        default=None,
        description="Optional iteration index for logging.",
    )
    criteria: str | None = Field(
        default=None,
        description="Optional criteria override for the judge metric.",
    )
    evaluation_steps: list[str] | None = Field(
        default=None,
        description="Optional evaluation steps override for the judge metric.",
    )
    threshold: float | None = Field(
        default=0.7,
        ge=0,
        le=1,
        description="Pass/fail threshold for the judge score (0-1).",
    )
    model: str | None = Field(
        default=None,
        description="Optional DeepEval model name override.",
    )


class JudgeResponse(BaseModel):
    score: float
    passed: bool
    reason: str | None = None


app = FastAPI(title="Opaque Performance Adapter", version="1.0.0")
opaque_clients: dict[str, OpaqueSDKClient] = {}
default_workflow_uuid = os.getenv("OPAQUE_WORKFLOW_UUID")


def get_client(workflow_uuid: str | None) -> OpaqueSDKClient:
    resolved_uuid = workflow_uuid or default_workflow_uuid
    if not resolved_uuid:
        raise HTTPException(
            status_code=400,
            detail="workflow_uuid is required when OPAQUE_WORKFLOW_UUID is not set",
        )
    if resolved_uuid in opaque_clients:
        return opaque_clients[resolved_uuid]
    try:
        parsed_uuid = uuid.UUID(resolved_uuid)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid workflow_uuid") from exc

    client = OpaqueSDKClient(parsed_uuid)
    opaque_clients[resolved_uuid] = client
    return client


@app.post("/invoke", response_model=InvokeResponse)
def invoke(request: InvokeRequest) -> InvokeResponse:
    """Invoke the configured workflow and return latency metrics."""
    client = get_client(request.workflow_uuid)

    try:
        payload: dict[str, Any] = {}
        prompt_length = 0

        if request.prompt is not None:
            payload["prompt"] = request.prompt
            prompt_length = len(request.prompt)
        elif request.redact is not None:
            # Best-effort compatibility: map redact payloads to prompt for workflows
            # that require a prompt field.
            if request.redact:
                payload["prompt"] = request.redact[0]
                prompt_length = len(request.redact[0])
                logger.warning("Received redact payload; mapping first redact entry to prompt for upstream compatibility.")
            else:
                payload["redact"] = request.redact
                prompt_length = 0

        if request.metadata:
            payload["metadata"] = request.metadata

        result = client.invoke(
            payload=payload,
            request_timeout_seconds=request.request_timeout_seconds,
            request_report=request.request_report,
        )
    except Exception as exc:  # pragma: no cover - runtime safety
        logger.exception("Workflow invocation failed")
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return InvokeResponse(
        latency_ms=result["latency_ms"],
        prompt_length=prompt_length,
        response=result["response"],
        report_ok=result.get("report_ok"),
        report_error=result.get("report_error"),
    )


@app.get("/healthz")
def healthcheck() -> dict[str, str]:
    """Simple health check endpoint for monitoring."""
    return {"status": "ok"}


@app.post("/judge", response_model=JudgeResponse)
def judge(request: JudgeRequest) -> JudgeResponse:
    """Evaluate model output with DeepEval's LLM-as-a-judge metric."""
    if not _DEEPEVAL_AVAILABLE:
        raise HTTPException(
            status_code=500,
            detail="DeepEval is not installed. Add deepeval to requirements and restart the adapter.",
        )

    if GEvalType is None or LLMTestCaseType is None or LLMTestCaseParamsType is None:
        raise HTTPException(
            status_code=500,
            detail="DeepEval is not available. Add deepeval to requirements and restart the adapter.",
        )

    model_name = request.model or os.getenv("DEEPEVAL_MODEL")
    criteria = request.criteria or (
        "Determine whether the actual output correctly answers the user input and matches the expected output."
    )
    evaluation_steps = request.evaluation_steps or [
        "Check that the answer addresses the user question.",
        "Verify key facts in the expected output are present and not contradicted.",
        "Penalize missing or incorrect vacation-day counts or breakdown details.",
    ]
    metric = GEvalType(
        name="Correctness",
        criteria=criteria,
        evaluation_steps=evaluation_steps,
        evaluation_params=[
            LLMTestCaseParamsType.INPUT,
            LLMTestCaseParamsType.EXPECTED_OUTPUT,
            LLMTestCaseParamsType.ACTUAL_OUTPUT,
        ],
        threshold=request.threshold or 0.7,
        model=model_name,
    )

    test_case = LLMTestCaseType(
        input=request.input,
        expected_output=request.expected_output,
        actual_output=request.actual_output,
    )
    metric.measure(test_case)

    score = metric.score if metric.score is not None else 0.0
    threshold = metric.threshold if metric.threshold is not None else 0.7
    passed = score >= threshold
    reason = getattr(metric, "reason", None)

    log_path = os.getenv("JUDGE_FAILURE_LOG_PATH") or "performance/judge-failures.jsonl"
    if not passed:
        entry = {
            "timestamp": datetime.now(UTC).isoformat(),
            "case_id": request.case_id,
            "pack": request.pack,
            "iteration": request.iteration,
            "score": score,
            "threshold": threshold,
            "reason": reason,
            "input": request.input,
            "expected_output": request.expected_output,
            "actual_output": request.actual_output,
        }
        try:
            logger.info("Writing judge failure log entry to %s", log_path)
            with Path(log_path).open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=True) + "\n")
        except Exception:  # pragma: no cover - best-effort logging
            logger.exception("Failed to write judge failure log")

    return JudgeResponse(score=score, passed=passed, reason=reason)
