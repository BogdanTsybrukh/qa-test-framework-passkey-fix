"""Audit logs export tests using authenticated UI flows."""

import re
from datetime import UTC, datetime
from pathlib import Path

import allure
import pytest
from playwright.sync_api import Page

from qa_test_framework.pages.audit_log_page import AuditLogPage
from qa_test_framework.pages.workspace_page import WorkspacePage
from qa_test_framework.utils.archive_utils import extract_zip
from qa_test_framework.utils.text_file_utils import find_line_containing


@allure.epic("Trust")
@allure.feature("Audit Logs")
@pytest.mark.regression
class TestAuditLogsExport:
    @allure.story("Export audit logs zip contains expected files and entries")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.ui
    @pytest.mark.sanity
    def test_export_audit_logs_zip_contains_create_workspace_entry(self, authenticated_page: Page, tmp_path: Path) -> None:
        """Export audit logs and verify the resulting zip contains expected files and a Create Workspace row."""
        workspace_page = WorkspacePage(authenticated_page)

        with allure.step("Create a new workspace to generate an audit log entry"):
            workspace_name = workspace_page.create_random_workspace()
            allure.attach(
                workspace_name,
                name="Workspace Name",
                attachment_type=allure.attachment_type.TEXT,
            )

        audit_log_page = AuditLogPage(authenticated_page)

        with allure.step("Navigate to organization audit logs"):
            audit_log_page.navigate()

        with allure.step("Wait for Create Workspace entry to appear"):
            audit_log_page.wait_for_workspace_activity(activity_name="Create Workspace", workspace_name=workspace_name)

        with allure.step("Export logs and save downloaded zip"):
            zip_path = audit_log_page.download_export_logs_zip(download_dir=tmp_path)

            assert zip_path.exists(), f"Expected export zip to be saved at {zip_path}"
            assert zip_path.suffix == ".zip", f"Expected a .zip download, got: {zip_path.name}"
            assert re.match(r"^auditlogs_\d{14}_[0-9a-fA-F]{8,64}\.zip$", zip_path.name), (
                f"Unexpected export zip filename: {zip_path.name}"
            )

        with allure.step("Unzip and verify expected files exist"):
            extract_dir = tmp_path / "auditlogs_export"
            extracted_paths = extract_zip(zip_path, extract_dir)
            extracted_names = sorted({p.name for p in extracted_paths})

            allure.attach(
                "\n".join(extracted_names),
                name="Extracted file names",
                attachment_type=allure.attachment_type.TEXT,
            )

            expected = {"signature.bin", "results.csv", "audit_log_query.txt"}
            for file_name in expected:
                assert any(p.name == file_name for p in extracted_paths), f"Expected '{file_name}' to exist in export zip"

        with allure.step("Verify results.csv contains Create Workspace entry for the new workspace"):
            csv_path_candidates = [p for p in extracted_paths if p.name == "results.csv"]
            assert csv_path_candidates, "Expected to find results.csv in extracted files"
            csv_path = csv_path_candidates[0]
            today_utc = datetime.now(UTC).date().isoformat()
            today_local = datetime.now().astimezone().date().isoformat()

            matched_line = find_line_containing(
                csv_path,
                required_substrings=["Create Workspace", workspace_name],
                tail_lines=200,
            )

            assert matched_line is not None, (
                "Expected to find a 'Create Workspace' entry in results.csv for the created workspace "
                f"'{workspace_name}', but no matching line was found"
            )

            allure.attach(matched_line, name="Matched CSV Line", attachment_type=allure.attachment_type.TEXT)

            assert ("WorkspaceManagement" in matched_line) or ("Workspace" in matched_line), (
                "Expected matched line to include a workspace-related category/entity"
            )
            assert (today_utc in matched_line) or (today_local in matched_line), (
                f"Expected matched line to include today's date ({today_utc} or {today_local})"
            )
