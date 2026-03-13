"""Thin wrapper around the Opaque WorkflowService used by the performance adapter."""

import os
import threading
import time
import uuid
from typing import Any

from dotenv import load_dotenv
from opaque.workflow import WorkflowService


class TrackingWorkflowService(WorkflowService):
    """WorkflowService that records attestation report creation results."""

    def __init__(self, workflow_uuid: uuid.UUID) -> None:
        super().__init__(workflow_uuid)
        # Map request_id -> status dict to support concurrent requests
        self.report_statuses: dict[str, dict[str, Any]] = {}
        # Thread-local storage for request_id to avoid race conditions in concurrent requests
        self._thread_local = threading.local()

    def set_request_id(self, request_id: str) -> None:
        """Set the request ID in thread-local storage for the current thread."""
        self._thread_local.request_id = request_id

    def get_request_id(self) -> str | None:
        """Get the request ID from thread-local storage for the current thread."""
        return getattr(self._thread_local, "request_id", None)

    def clear_request_id(self) -> None:
        """Clear the request ID from thread-local storage for the current thread."""
        if hasattr(self._thread_local, "request_id"):
            delattr(self._thread_local, "request_id")

    def submit(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        # Use the request_id set by invoke() via thread-local storage, or generate one if called directly
        request_id = self.get_request_id() or str(uuid.uuid4())
        # Initialize status entry for this request
        self.report_statuses[request_id] = {"ok": None, "error": None}
        try:
            return super().submit(*args, **kwargs)
        finally:
            # Clear thread-local request ID after submit completes
            self.clear_request_id()

    def create_attestation_report(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> str:
        # Get request_id from thread-local storage
        request_id = self.get_request_id()
        try:
            report_uuid = super()._create_attestation_report(*args, **kwargs)
        except Exception as exc:
            # Record failure but propagate so the SDK can log it
            if request_id:
                self.report_statuses[request_id] = {"ok": False, "error": str(exc)}
            raise
        else:
            if request_id:
                self.report_statuses[request_id] = {"ok": True, "error": None}
            return report_uuid


class OpaqueSDKClient:
    """Convenience wrapper that loads configuration from environment variables."""

    def __init__(self, workflow_uuid: uuid.UUID | None = None) -> None:
        load_dotenv()

        api_key = os.environ["OPAQUE_API_KEY"]
        workflow_uuid_env = os.environ["OPAQUE_WORKFLOW_UUID"]
        dataplane_domain = os.environ["OPAQUE_DATAPLANE_DOMAIN"]
        rest_url = os.environ["OPAQUE_REST_URL"]

        # The workflow SDK expects these names in the environment.
        os.environ["OPAQUE_API_KEY"] = api_key
        os.environ["OPAQUE_REST_URL"] = rest_url
        os.environ["OPAQUE_DATAPLANE_DOMAIN"] = dataplane_domain

        self.workflow_uuid = workflow_uuid or uuid.UUID(workflow_uuid_env)
        self.client = TrackingWorkflowService(self.workflow_uuid)

        timeout = os.getenv("OPAQUE_CLIENT_TIMEOUT_SECONDS")
        self.default_timeout = int(timeout) if timeout else None
        # When true the SDK will request attestation reports, enabling the report-generation header.
        self.request_report = os.getenv("OPAQUE_REQUEST_REPORT", "false").lower() in (
            "1",
            "true",
            "yes",
        )

    def invoke(
        self,
        payload: dict[str, Any],
        *,
        request_timeout_seconds: int | None = None,
        request_report: bool | None = None,
    ) -> dict[str, Any]:
        """Submit prompt to the configured workflow and capture latency."""
        timeout_seconds = request_timeout_seconds or self.default_timeout
        effective_request_report = self.request_report if request_report is None else request_report
        submit_kwargs: dict[str, Any] = {"request_report": effective_request_report}
        if timeout_seconds:
            submit_kwargs["request_timeout_seconds"] = timeout_seconds

        # Generate unique request ID for this specific invoke call
        # This allows us to track status for concurrent requests
        request_id = str(uuid.uuid4())
        # Set request_id in thread-local storage so submit() can use it
        # This avoids race conditions when multiple invoke() calls happen concurrently
        self.client.set_request_id(request_id)

        start = time.perf_counter()
        try:
            response = self.client.submit(payload, **submit_kwargs)
        finally:
            # Clean up thread-local storage
            self.client.clear_request_id()
        latency_ms = (time.perf_counter() - start) * 1000.0

        prompt_length = 0
        if isinstance(payload.get("prompt"), str):
            prompt_length = len(payload["prompt"])
        elif isinstance(payload.get("redact"), list) and payload["redact"]:
            prompt_length = len(payload["redact"][0])

        # Retrieve status for this specific request
        report_status = self.client.report_statuses.get(request_id)
        # Clean up old status entries (keep only last 1000 to prevent memory leak)
        if len(self.client.report_statuses) > 1000:
            # Remove oldest entries (simple FIFO - remove first 500)
            oldest_ids = list(self.client.report_statuses.keys())[:500]
            for old_id in oldest_ids:
                self.client.report_statuses.pop(old_id, None)

        return {
            "latency_ms": latency_ms,
            "response": response,
            "prompt_length": prompt_length,
            "report_ok": (None if not effective_request_report else (report_status["ok"] if report_status else None)),
            "report_error": (report_status["error"] if effective_request_report and report_status else None),
        }
