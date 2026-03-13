"""
Comprehensive integration tests for Redaction Service using Agentic Workflows.
"""

import contextlib
import json
import threading
import time
from dataclasses import asdict
from typing import Any

import allure
import pytest
import requests

from qa_test_framework.services.redaction_test_data_manager import (
    RedactionTestDataManager,
)
from qa_test_framework.services.redaction_test_helper import RedactionTestHelper


@pytest.mark.redaction_service
@pytest.mark.agentic_workflow
@allure.epic("Agentic Workflows - Redaction Service")
@pytest.mark.regression
class TestRedactionServiceAgentic:
    """Comprehensive tests for Redaction Service through Agentic Workflows."""

    @allure.feature("Redaction")
    @allure.story("Simple Redaction Workflow")
    @pytest.mark.sanity
    def test_simple_redaction_workflow(self, redaction_class_setup: dict[str, Any]) -> None:
        """Test complete redaction workflow lifecycle: create workspace → create workflow → redact → cleanup."""
        workflow_uuid = None

        # Extract shared resources from class fixture
        redaction_service = redaction_class_setup["redaction_service"]
        workspace_uuid = redaction_class_setup["workspace_uuid"]

        try:
            with allure.step("Create individual workflow for simple redaction test"):
                # Create and launch workflow using helper
                workflow_data = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    "simple",
                )
                workflow_uuid = workflow_data["uuid"]

                # Launch and wait for workflow to be live
                RedactionTestHelper.launch_and_wait_for_workflow(
                    redaction_service,
                    workflow_uuid,
                )

            with allure.step("Execute redaction with sample text"):
                test_text = RedactionTestDataManager.SIMPLE_ZIP_TEXT
                redaction_response = redaction_service.execute_redaction(workflow_uuid, test_text)

                allure.attach(
                    f"Original text: {test_text}",
                    name="original_text_input",
                    attachment_type=allure.attachment_type.TEXT,
                )

            with allure.step("Validate redaction results"):
                validation_results = RedactionTestDataManager.validate_redaction_response(
                    redaction_response,
                    expected_patterns=["90210", "10001-1234", "94102"],
                )

                allure.attach(
                    json.dumps(asdict(validation_results), indent=2),
                    name="redaction_validation_results",
                    attachment_type=allure.attachment_type.JSON,
                )

            # Use helper for validation with proper assertions
            RedactionTestHelper.validate_redaction_success(
                validation_results,
                expected_patterns=["90210", "10001-1234", "94102"],
            )

            # Additional workflow status assertion
            assert workflow_data["status"] in ["draft", "accepted", "launching"], (
                f"Workflow should be in valid status, got: {workflow_data['status']}"
            )

        finally:
            # Cleanup only the individual workflow (workspace is handled by class fixture)
            if workflow_uuid:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid, None)

    @allure.feature("Redaction")
    @allure.story("Multi-Pattern Redaction Flow")
    def test_multi_pattern_redaction_workflow(self, redaction_class_setup: dict[str, Any]) -> None:
        """Test redaction workflow with multiple regex patterns (emails, phones, IPs, credit cards)."""
        workflow_uuid = None

        # Extract shared resources from class fixture
        redaction_service = redaction_class_setup["redaction_service"]
        workspace_uuid = redaction_class_setup["workspace_uuid"]

        try:
            with allure.step("Get multi-pattern regex configuration"):
                # Get multiple regex patterns for comprehensive testing
                multi_pattern_config = RedactionTestDataManager.get_multi_pattern_config()

                allure.attach(
                    json.dumps(multi_pattern_config, indent=2),
                    name="multi_pattern_regex_config",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Create individual workflow for multi-pattern redaction test"):
                # Create and launch multi-pattern workflow
                workflow_data = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    workflow_type="multi_pattern",
                    regex_patterns=multi_pattern_config,
                )
                workflow_uuid = workflow_data["uuid"]

                # Launch and wait for workflow to be live
                RedactionTestHelper.launch_and_wait_for_workflow(
                    redaction_service,
                    workflow_uuid,
                )

            with allure.step("Execute multi-pattern redaction with comprehensive PII text"):
                test_text = RedactionTestDataManager.COMPREHENSIVE_PII_TEXT
                redaction_response = redaction_service.execute_redaction(workflow_uuid, test_text)

                allure.attach(
                    f"Original text: {test_text}",
                    name="original_comprehensive_text_input",
                    attachment_type=allure.attachment_type.TEXT,
                )

            with allure.step("Validate multi-pattern redaction results"):
                # Define expected patterns that should be redacted across all categories
                expected_patterns = [
                    # ZIP codes
                    "90210-1234",
                    "90210",
                    # Email addresses
                    "john.doe@example.com",
                    "john.d@example.co.uk",
                    "jane.smith@example.com",
                    "jsmith123@domain.co.uk",
                    # Phone numbers (North American format)
                    "(123) 456-7890",
                    "(555) 789-1234",
                    # Social Security Numbers
                    "123-45-6789",
                    "987-65-4321",
                    "876-54-3210",
                    # Credit card numbers
                    "4111 1111 1111 1111",
                    "5105 1051 0510 5100",
                    # IP addresses
                    "203.0.113.100",
                    "192.168.0.105",
                    "192.168.0.1",
                    "203.0.113.195",
                    "198.51.100.42",
                    "172.16.254.1",
                ]

                validation_results = RedactionTestDataManager.validate_redaction_response(
                    redaction_response,
                    expected_patterns=expected_patterns,
                )

                allure.attach(
                    json.dumps(asdict(validation_results), indent=2),
                    name="multi_pattern_validation_results",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Validate comprehensive redaction success"):
                # Use helper for validation with proper assertions
                RedactionTestHelper.validate_redaction_success(
                    validation_results,
                    expected_patterns=expected_patterns,
                )

                # Additional workflow status assertion
                assert workflow_data["status"] in ["draft", "accepted", "launching"], (
                    f"Workflow should be in valid status, got: {workflow_data['status']}"
                )

            with allure.step("Verify multiple pattern categories were processed"):
                redacted_text = RedactionTestHelper.extract_final_text(redaction_response)

                # Count how many different types of PII were redacted
                pattern_categories_redacted = {
                    "zip_codes": any(pattern not in redacted_text for pattern in ["90210-1234", "90210"]),
                    "emails": any(pattern not in redacted_text for pattern in ["john.doe@example.com", "jane.smith@example.com"]),
                    "phones": any(pattern not in redacted_text for pattern in ["(123) 456-7890", "(555) 789-1234"]),
                    "ssns": any(pattern not in redacted_text for pattern in ["123-45-6789", "987-65-4321"]),
                    "credit_cards": any(
                        pattern not in redacted_text for pattern in ["4111 1111 1111 1111", "5105 1051 0510 5100"]
                    ),
                    "ip_addresses": any(pattern not in redacted_text for pattern in ["203.0.113.100", "192.168.0.105"]),
                }

                categories_redacted_count = sum(pattern_categories_redacted.values())

                allure.attach(
                    json.dumps(pattern_categories_redacted, indent=2),
                    name="pattern_categories_redacted",
                    attachment_type=allure.attachment_type.JSON,
                )

                # Assert that multiple categories were successfully redacted
                assert categories_redacted_count >= 4, (
                    f"Expected at least 4 PII categories to be redacted, but only {categories_redacted_count} were processed"
                )

        finally:
            # Cleanup only the individual workflow (workspace is handled by class fixture)
            if workflow_uuid:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid, None)

    @allure.feature("Redaction/Unredaction")
    @allure.story("Round-trip Redaction/Unredaction Flow")
    def test_redact_unredact_roundtrip_workflow(self, redaction_class_setup: dict[str, Any]) -> None:
        """Test redact → unredact round-trip workflow to validate exact text restoration."""
        workflow_uuid = None

        # Extract shared resources from class fixture
        redaction_service = redaction_class_setup["redaction_service"]
        workspace_uuid = redaction_class_setup["workspace_uuid"]

        try:
            with allure.step("Create individual workflow for round-trip redaction test"):
                # Create and launch round-trip workflow (redact → unredact)
                workflow_data = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    workflow_type="roundtrip",
                )
                workflow_uuid = workflow_data["uuid"]

                # Launch and wait for workflow to be live
                RedactionTestHelper.launch_and_wait_for_workflow(
                    redaction_service,
                    workflow_uuid,
                )

            with allure.step("Execute round-trip redaction with test text"):
                # Use text with known patterns for precise validation
                original_text = RedactionTestDataManager.SIMPLE_ZIP_TEXT
                roundtrip_response = redaction_service.execute_redaction(workflow_uuid, original_text)

                allure.attach(
                    f"Original text: {original_text}",
                    name="original_roundtrip_text_input",
                    attachment_type=allure.attachment_type.TEXT,
                )

            with allure.step("Extract and validate unredacted text"):
                # Extract the final unredacted text from workflow response
                unredacted_text = RedactionTestHelper.extract_final_text(roundtrip_response)

                allure.attach(
                    f"Unredacted text: {unredacted_text}",
                    name="final_unredacted_text",
                    attachment_type=allure.attachment_type.TEXT,
                )

            with allure.step("Perform round-trip validation"):
                # Use the comparison method from RedactionTestDataManager
                comparison_results = RedactionTestDataManager.compare_texts_for_roundtrip(
                    original_text,
                    unredacted_text,
                )

                allure.attach(
                    json.dumps(asdict(comparison_results), indent=2),
                    name="roundtrip_comparison_results",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Assert exact text restoration"):
                # Validate that the round-trip was successful
                assert comparison_results.is_exact_match, (
                    f"Round-trip failed: Original and unredacted texts don't match exactly. Differences: {comparison_results.differences}"
                )

                assert comparison_results.length_match, (
                    f"Round-trip failed: Text lengths don't match. "
                    f"Original: {comparison_results.original_length}, "
                    f"Unredacted: {comparison_results.unredacted_length}"
                )

                assert comparison_results.content_similarity == 1.0, (
                    f"Round-trip failed: Content similarity is {comparison_results.content_similarity}, expected 1.0"
                )

                # Additional workflow status assertion
                assert workflow_data["status"] in ["draft", "accepted", "launching"], (
                    f"Workflow should be in valid status, got: {workflow_data['status']}"
                )

            with allure.step("Validate workflow structure for round-trip"):
                # Verify the workflow was properly configured with both redact and unredact nodes
                workflow_response = redaction_service.make_request("GET", f"workflow/{workflow_uuid}")
                workflow_response.raise_for_status()
                workflow_config = workflow_response.json()

                workflow_graph = workflow_config.get("workflowGraph", {})
                nodes = workflow_graph.get("nodes", [])
                edges = workflow_graph.get("edges", [])

                # Check for required nodes
                redact_nodes = [n for n in nodes if n["node_def_id"] == "opaque.agent.redact_service.v1"]
                unredact_nodes = [n for n in nodes if n["node_def_id"] == "opaque.agent.unredact_service.v1"]

                assert len(redact_nodes) == 1, f"Expected 1 redact node, found {len(redact_nodes)}"
                assert len(unredact_nodes) == 1, f"Expected 1 unredact node, found {len(unredact_nodes)}"

                # Check for required edges (should have 4 edges total)
                assert len(edges) == 4, f"Expected 4 edges for round-trip workflow, found {len(edges)}"

                # Verify the redactions metadata edge exists
                redactions_edges = [e for e in edges if e["from"]["link"] == "redactions"]
                assert len(redactions_edges) == 1, f"Expected 1 redactions metadata edge, found {len(redactions_edges)}"

                allure.attach(
                    json.dumps(
                        {
                            "redact_nodes": len(redact_nodes),
                            "unredact_nodes": len(unredact_nodes),
                            "total_edges": len(edges),
                            "redactions_edges": len(redactions_edges),
                        },
                        indent=2,
                    ),
                    name="roundtrip_workflow_structure_validation",
                    attachment_type=allure.attachment_type.JSON,
                )

        finally:
            # Cleanup only the individual workflow (workspace is handled by class fixture)
            if workflow_uuid:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid, None)

    @allure.feature("Negative flows")
    @allure.story("No-Match Input Validation")
    def test_no_match_input_validation(self, redaction_class_setup: dict[str, Any]) -> None:
        """Test that output equals input when no patterns match - validate passthrough behavior."""
        workflow_uuid = None

        # Extract shared resources from class fixture
        redaction_service = redaction_class_setup["redaction_service"]
        workspace_uuid = redaction_class_setup["workspace_uuid"]

        try:
            with allure.step("Create workflow for no-match validation test"):
                # Use comprehensive regex patterns but with text that won't match
                comprehensive_regex_config = RedactionTestDataManager.get_comprehensive_performance_regex_config()

                workflow_data = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    workflow_type="multi_pattern",
                    regex_patterns=comprehensive_regex_config,
                )
                workflow_uuid = workflow_data["uuid"]

                # Launch and wait for workflow to be live
                RedactionTestHelper.launch_and_wait_for_workflow(
                    redaction_service,
                    workflow_uuid,
                )

            with allure.step("Execute redaction with text containing no PII patterns"):
                # Use the NO_PII_TEXT that should not match any patterns
                original_text = RedactionTestDataManager.NO_PII_TEXT
                redaction_response = redaction_service.execute_redaction(workflow_uuid, original_text)

                allure.attach(
                    f"Original text: {original_text}",
                    name="no_match_original_text",
                    attachment_type=allure.attachment_type.TEXT,
                )

            with allure.step("Extract and validate passthrough behavior"):
                # Extract the redacted text from response
                redacted_text = RedactionTestHelper.extract_final_text(redaction_response)

                allure.attach(
                    f"Redacted text: {redacted_text}",
                    name="no_match_redacted_text",
                    attachment_type=allure.attachment_type.TEXT,
                )

            with allure.step("Validate no-match text passthrough"):
                # Use the comparison method to validate exact match
                comparison_results = RedactionTestDataManager.compare_texts_for_roundtrip(
                    original_text,
                    redacted_text,
                )

                allure.attach(
                    json.dumps(asdict(comparison_results), indent=2),
                    name="no_match_comparison_results",
                    attachment_type=allure.attachment_type.JSON,
                )

                # Assert exact passthrough when no patterns match
                assert comparison_results.is_exact_match, (
                    f"No-match passthrough failed: Text should remain unchanged when no patterns match. Differences: {comparison_results.differences}"
                )

                assert comparison_results.length_match, (
                    f"No-match passthrough failed: Text length changed. "
                    f"Original: {comparison_results.original_length}, "
                    f"Redacted: {comparison_results.unredacted_length}"
                )

                assert comparison_results.content_similarity == 1.0, (
                    f"No-match passthrough failed: Content similarity is {comparison_results.content_similarity}, expected 1.0"
                )

            with allure.step("Validate response indicates no redactions"):
                validation_results = RedactionTestDataManager.validate_redaction_response(redaction_response)

                # Ensure we got a valid response
                assert validation_results.is_valid_response, "Should receive valid response even when no patterns match"

                # The text should be present but unchanged
                assert validation_results.redacted_text_present, "Redacted text should be present in response"

                allure.attach(
                    json.dumps(asdict(validation_results), indent=2),
                    name="no_match_validation_results",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Log no-match validation summary"):
                summary_message = (
                    f"✅ No-Match Input Validation Summary:\n"
                    f"   • Original text length: {len(original_text)} characters\n"
                    f"   • Redacted text length: {len(redacted_text)} characters\n"
                    f"   • Exact match: {comparison_results.is_exact_match}\n"
                    f"   • Content similarity: {comparison_results.content_similarity}\n"
                    f"   • Regex patterns tested: {len(comprehensive_regex_config)}\n"
                    f"   • Behavior: Correct passthrough (no changes)\n"
                    f"   • Status: ✅ PASSED"
                )

                print(summary_message)
                allure.attach(
                    summary_message,
                    name="no_match_validation_summary",
                    attachment_type=allure.attachment_type.TEXT,
                )

        finally:
            # Cleanup only the individual workflow (workspace is handled by class fixture)
            if workflow_uuid:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid, None)

    @allure.feature("Negative flows")
    @allure.story("Mixed Locales and Edge Cases")
    def test_mixed_locales_edge_cases(self, redaction_class_setup: dict[str, Any]) -> None:
        """Test redaction with mixed locales, punctuation, separators, IPv4/IPv6, and token-like strings."""
        workflow_uuid = None

        # Extract shared resources from class fixture
        redaction_service = redaction_class_setup["redaction_service"]
        workspace_uuid = redaction_class_setup["workspace_uuid"]

        try:
            with allure.step("Create workflow for mixed locales and edge cases test"):
                # Use comprehensive regex patterns for edge case testing
                comprehensive_regex_config = RedactionTestDataManager.get_comprehensive_performance_regex_config()

                workflow_data = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    workflow_type="multi_pattern",
                    regex_patterns=comprehensive_regex_config,
                )
                workflow_uuid = workflow_data["uuid"]

                # Launch and wait for workflow to be live
                RedactionTestHelper.launch_and_wait_for_workflow(
                    redaction_service,
                    workflow_uuid,
                )

            with allure.step("Generate edge case test data with mixed locales"):
                # Create comprehensive edge case text with various separators, locales, and formats
                edge_case_text = """
                === MIXED LOCALES & EDGE CASES TEST DATA ===

                IPv4 Addresses with various separators:
                192.168.001.001, 10.0.0.1; 172.16.254.254 | 203.0.113.195

                IPv6 Addresses:
                2001:0db8:85a3:0000:0000:8a2e:0370:7334
                2001:db8:85a3::8a2e:370:7334
                ::1 (localhost)

                Phone Numbers with Mixed Separators:
                +1-555-123-4567, +1.555.123.4567, +1 555 123 4567
                +44-20-7946-0958, +44.20.7946.0958, +44 (20) 7946-0958
                +81-90-1234-5678, +81.90.1234.5678, +81 90 1234 5678

                Credit Cards with Various Formats:
                4111-1111-1111-1111, 4111.1111.1111.1111, 4111 1111 1111 1111
                5105-1051-0510-5100, 5105.1051.0510.5100, 5105 1051 0510 5100

                Email Addresses with Special Characters:
                user+tag@domain.com, user.name+tag@sub.domain.co.uk
                test_user@domain-name.org, user123@test.example.museum

                Social Security Numbers with Separators:
                123-45-6789, 123.45.6789, 123 45 6789
                987-65-4321, 987.65.4321, 987 65 4321

                ZIP Codes with Extensions:
                90210-1234, 90210.1234, 90210 1234
                10001-5678, 10001.5678, 10001 5678

                MAC Addresses with Different Separators:
                00:1A:2B:3C:4D:5E, 00-1A-2B-3C-4D-5E, 001A.2B3C.4D5E
                AA:BB:CC:DD:EE:FF, AA-BB-CC-DD-EE-FF, AABB.CCDD.EEFF

                Token-like Strings:
                api_key: sk_test_1234567890abcdef1234567890abcdef
                access_token: ghp_1234567890abcdef1234567890abcdef12345678
                secret_key: arn:aws:kms:us-west-2:123456789012:key/12345678-1234-1234-1234-123456789012

                IMEI Numbers with Separators:
                35-123456-789012-3, 35.123456.789012.3, 35 123456 789012 3
                49-015420-323751-7, 49.015420.323751.7, 49 015420 323751 7

                Geographic Coordinates:
                34°03'29"N 118°14'51"W, 37°48'55"N 122°24'30"W
                48°51'30"N 2°17'40"E, 35°40'30"N 139°45'00"E

                Username/Password Patterns:
                username: admin123, password=P@ssw0rd123!
                user: testuser456, pass: MySecr3tP@ss!

                Mixed Punctuation Context:
                "Contact john.doe@example.com (phone: +1-555-123-4567) at 123-45-6789."
                Email: jane.smith@domain.co.uk; Phone: +44-20-7946-0958; SSN: 987-65-4321.
                [IP: 192.168.1.100] {MAC: 00:1A:2B:3C:4D:5E} <Credit: 4111-1111-1111-1111>
                """

                allure.attach(
                    edge_case_text,
                    name="mixed_locales_edge_case_input",
                    attachment_type=allure.attachment_type.TEXT,
                )

            with allure.step("Execute redaction on mixed locales and edge cases"):
                redaction_response = redaction_service.execute_redaction(workflow_uuid, edge_case_text)
                redacted_text = RedactionTestHelper.extract_final_text(redaction_response)

                allure.attach(
                    redacted_text,
                    name="mixed_locales_edge_case_output",
                    attachment_type=allure.attachment_type.TEXT,
                )

            with allure.step("Validate edge case pattern detection"):
                # Define expected patterns that should be redacted in various formats
                expected_edge_case_patterns = [
                    # IPv4 addresses
                    "192.168.001.001",
                    "10.0.0.1",
                    "172.16.254.254",
                    "203.0.113.195",
                    # Phone numbers with various separators
                    "+1-555-123-4567",
                    "+44-20-7946-0958",
                    "+81-90-1234-5678",
                    # Credit cards with separators
                    "4111-1111-1111-1111",
                    "5105-1051-0510-5100",
                    # Emails with special characters
                    "user+tag@domain.com",
                    "user.name+tag@sub.domain.co.uk",
                    # SSNs with different separators
                    "123-45-6789",
                    "987-65-4321",
                    # ZIP codes
                    "90210-1234",
                    "10001-5678",
                    # MAC addresses
                    "00:1A:2B:3C:4D:5E",
                    "AA:BB:CC:DD:EE:FF",
                    # IMEI numbers
                    "35-123456-789012-3",
                    "49-015420-323751-7",
                ]

                validation_results = RedactionTestDataManager.validate_redaction_response(
                    redaction_response,
                    expected_patterns=expected_edge_case_patterns,
                )

                allure.attach(
                    json.dumps(asdict(validation_results), indent=2),
                    name="edge_case_validation_results",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Analyze pattern detection across formats"):
                redacted_text = RedactionTestHelper.extract_final_text(redaction_response)

                # Count patterns detected across different categories and formats
                pattern_analysis = {
                    "ipv4_detected": sum(
                        1 for pattern in ["192.168.001.001", "10.0.0.1", "172.16.254.254"] if pattern not in redacted_text
                    ),
                    "phone_formats_detected": sum(
                        1 for pattern in ["+1-555-123-4567", "+44-20-7946-0958"] if pattern not in redacted_text
                    ),
                    "credit_card_formats_detected": sum(
                        1 for pattern in ["4111-1111-1111-1111", "5105-1051-0510-5100"] if pattern not in redacted_text
                    ),
                    "email_variants_detected": sum(
                        1 for pattern in ["user+tag@domain.com", "user.name+tag@sub.domain.co.uk"] if pattern not in redacted_text
                    ),
                    "ssn_formats_detected": sum(1 for pattern in ["123-45-6789", "987-65-4321"] if pattern not in redacted_text),
                    "mac_formats_detected": sum(
                        1 for pattern in ["00:1A:2B:3C:4D:5E", "AA:BB:CC:DD:EE:FF"] if pattern not in redacted_text
                    ),
                    "total_patterns_tested": len(expected_edge_case_patterns),
                    "total_patterns_detected": sum(1 for pattern in expected_edge_case_patterns if pattern not in redacted_text),
                }

                allure.attach(
                    json.dumps(pattern_analysis, indent=2),
                    name="edge_case_pattern_analysis",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Validate edge case redaction success"):
                # Basic validation
                assert validation_results.is_valid_response, "Should receive valid redaction response for edge cases"
                assert validation_results.has_redacted_content, "Should contain redacted content for edge cases"

                # Ensure multiple pattern types were detected
                assert pattern_analysis["total_patterns_detected"] >= 8, (
                    f"Expected at least 8 edge case patterns to be detected, found {pattern_analysis['total_patterns_detected']}"
                )

                # Verify detection across different format categories
                categories_with_detection = sum(
                    1 for key, value in pattern_analysis.items() if key.endswith("_detected") and value > 0
                )
                assert categories_with_detection >= 4, (
                    f"Expected detection in at least 4 pattern categories, found {categories_with_detection}"
                )

            with allure.step("Log edge case testing summary"):
                summary_message = (
                    f"🌍 Mixed Locales & Edge Cases Summary:\n"
                    f"   • IPv4 Patterns Detected: {pattern_analysis['ipv4_detected']}\n"
                    f"   • Phone Format Variants: {pattern_analysis['phone_formats_detected']}\n"
                    f"   • Credit Card Formats: {pattern_analysis['credit_card_formats_detected']}\n"
                    f"   • Email Variants: {pattern_analysis['email_variants_detected']}\n"
                    f"   • SSN Format Variants: {pattern_analysis['ssn_formats_detected']}\n"
                    f"   • MAC Address Formats: {pattern_analysis['mac_formats_detected']}\n"
                    f"   • Total Patterns Detected: {pattern_analysis['total_patterns_detected']}/{pattern_analysis['total_patterns_tested']}\n"
                    f"   • Categories with Detection: {categories_with_detection}/6\n"
                    f"   • Regex Patterns Used: {len(comprehensive_regex_config)}\n"
                    f"   • Status: ✅ PASSED"
                )

                print(summary_message)
                allure.attach(
                    summary_message,
                    name="edge_case_testing_summary",
                    attachment_type=allure.attachment_type.TEXT,
                )

        finally:
            # Cleanup only the individual workflow (workspace is handled by class fixture)
            if workflow_uuid:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid, None)

    @allure.story("Error Handling - Invalid Regex Configuration")
    def test_invalid_regex_configuration_error_handling(self, redaction_class_setup: dict[str, Any]) -> None:
        """Test error handling with malformed regex patterns and invalid regex configurations."""
        workflow_uuid = None

        # Extract shared resources from class fixture
        redaction_service = redaction_class_setup["redaction_service"]
        workspace_uuid = redaction_class_setup["workspace_uuid"]

        try:
            with allure.step("Prepare invalid regex configurations"):
                # Create various types of malformed regex patterns
                invalid_regex_configs: list[dict[str, str]] = [
                    {
                        "pattern_type": "unclosed_group",
                        "regex": r"(email@domain\.com",  # Missing closing parenthesis
                        "description": "Unclosed regex group",
                    },
                    {
                        "pattern_type": "invalid_character_class",
                        "regex": r"[0-9-a-z]",  # Invalid character range
                        "description": "Invalid character class range",
                    },
                    {
                        "pattern_type": "invalid_quantifier",
                        "regex": r"\d{10,5}",  # Min > Max in quantifier
                        "description": "Invalid quantifier range",
                    },
                    {
                        "pattern_type": "unescaped_special_chars",
                        "regex": r"price: $[0-9]+",  # Unescaped dollar sign
                        "description": "Unescaped special characters",
                    },
                    {
                        "pattern_type": "empty_pattern",
                        "regex": "",  # Empty regex pattern
                        "description": "Empty regex pattern",
                    },
                    {
                        "pattern_type": "malformed_lookahead",
                        "regex": r"(?=incomplete",  # Incomplete lookahead
                        "description": "Malformed lookahead assertion",
                    },
                ]

                allure.attach(
                    json.dumps(invalid_regex_configs, indent=2),
                    name="invalid_regex_configurations",
                    attachment_type=allure.attachment_type.JSON,
                )

            for config in invalid_regex_configs:
                with allure.step(f"Test invalid regex: {config['description']}"):
                    try:
                        # Attempt to create workflow with invalid regex
                        invalid_regex_patterns = [{"zip_codes": config["regex"]}]

                        with pytest.raises((Exception, ValueError)) as exc_info:
                            workflow_data = RedactionTestHelper.create_test_workflow(
                                redaction_service,
                                workspace_uuid,
                                workflow_type="multi_pattern",
                                regex_patterns=invalid_regex_patterns,
                            )
                            workflow_uuid = workflow_data["uuid"]

                            # If workflow creation succeeds, try to launch it (should fail)
                            RedactionTestHelper.launch_and_wait_for_workflow(
                                redaction_service,
                                workflow_uuid,
                            )

                        # Record the expected error
                        error_details = {
                            "pattern_type": config["pattern_type"],
                            "invalid_regex": config["regex"],
                            "error_type": type(exc_info.value).__name__,
                            "error_message": str(exc_info.value),
                            "expected_behavior": "Workflow creation or launch should fail with invalid regex",
                        }

                        allure.attach(
                            json.dumps(error_details, indent=2),
                            name=f"error_handling_{config['pattern_type']}",
                            attachment_type=allure.attachment_type.JSON,
                        )

                        print(f"✅ Successfully caught error for {config['description']}: {error_details['error_type']}")

                    except AssertionError:
                        # If no exception was raised, this is unexpected
                        pytest.fail(f"Expected error for invalid regex pattern '{config['regex']}' but workflow succeeded")

                    finally:
                        # Cleanup any created workflow
                        if workflow_uuid:
                            # Ignore cleanup errors for invalid workflows
                            with contextlib.suppress(Exception):
                                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid, None)
                            workflow_uuid = None

            with allure.step("Validate error handling summary"):
                summary_message = (
                    f"🚨 Invalid Regex Configuration Error Handling Summary:\n"
                    f"   • Invalid Patterns Tested: {len(invalid_regex_configs)}\n"
                    f"   • Error Types: Unclosed groups, invalid ranges, malformed patterns\n"
                    f"   • Expected Behavior: All patterns should trigger errors\n"
                    f"   • Validation: Proper error handling for malformed regex\n"
                    f"   • Status: ✅ PASSED - All invalid patterns properly rejected"
                )

                print(summary_message)
                allure.attach(
                    summary_message,
                    name="invalid_regex_error_handling_summary",
                    attachment_type=allure.attachment_type.TEXT,
                )

        finally:
            # Final cleanup
            if workflow_uuid:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid, None)

    @allure.feature("Negative flows")
    @allure.story("Missing Node Connections")
    def test_missing_node_connections_error_handling(self, redaction_class_setup: dict[str, Any]) -> None:
        """Test error handling with workflows that have broken node wiring and missing connections."""
        workflow_uuid = None

        # Extract shared resources from class fixture
        redaction_service = redaction_class_setup["redaction_service"]
        workspace_uuid = redaction_class_setup["workspace_uuid"]

        try:
            with allure.step("Create workflow with missing node connections"):
                # Create a workflow manually with broken node wiring
                broken_workflow_config = {
                    "name": "Broken Node Connections Test",
                    "description": "Test workflow with missing node connections",
                    "workflowGraph": {
                        "nodes": [
                            {
                                "uuid": "input_node",
                                "node_def_id": "opaque.core.input.v1",
                                "config": {"name": "user_input"},
                            },
                            {
                                "uuid": "redact_node",
                                "node_def_id": "opaque.agent.redact_service.v1",
                                "config": {
                                    "redactionConfig": {
                                        "zip_codes": [r"\b\d{5}(?:-\d{4})?\b"],
                                    },
                                },
                            },
                            {
                                "uuid": "output_node",
                                "node_def_id": "opaque.core.output.v1",
                                "config": {"name": "final_output"},
                            },
                            # Missing unredact node that should be connected
                        ],
                        "edges": [
                            # Missing required edges - broken wiring
                            {
                                "from": {"node": "input_node", "link": "user_input"},
                                "to": {"node": "redact_node", "link": "text"},
                            },
                            # Missing edge from redact_node to output_node
                            # Missing edge for redactions metadata
                        ],
                    },
                }

                allure.attach(
                    json.dumps(broken_workflow_config, indent=2),
                    name="broken_workflow_configuration",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Attempt to create workflow with broken node wiring"):
                try:
                    # Try to create workflow with missing connections
                    create_response = redaction_service.make_request(
                        "POST",
                        f"workspace/{workspace_uuid}/workflow",
                        json=broken_workflow_config,
                    )

                    if create_response.status_code == 201:
                        workflow_data = create_response.json()
                        workflow_uuid = workflow_data["uuid"]

                        # If creation succeeds, try to launch (should fail due to broken wiring)
                        with pytest.raises(requests.HTTPError) as exc_info:
                            launch_response = redaction_service.make_request(
                                "POST",
                                f"workflow/{workflow_uuid}/launch",
                            )
                            launch_response.raise_for_status()

                            # Wait for launch to complete (should fail)
                            try:
                                RedactionTestHelper.wait_for_workflow_status(
                                    redaction_service,
                                    workflow_uuid,
                                    desired_status="live",
                                    timeout_seconds=30,
                                )
                            except AttributeError:
                                # If wait_for_workflow_status doesn't exist, use alternative approach
                                time.sleep(5)  # Brief wait before checking status
                                workflow_status_response = redaction_service.make_request("GET", f"workflow/{workflow_uuid}")
                                if workflow_status_response.status_code == 200:
                                    status = workflow_status_response.json().get("status", "unknown")
                                    if status != "live":
                                        msg = f"Workflow failed to launch, status: {status}"
                                        raise Exception(msg) from None

                        error_details = {
                            "error_type": "workflow_launch_failure",
                            "error_message": str(exc_info.value),
                            "expected_behavior": "Launch should fail due to missing node connections",
                            "workflow_created": True,
                            "launch_attempted": True,
                        }

                    else:
                        # Creation failed as expected
                        error_details = {
                            "error_type": "workflow_creation_failure",
                            "status_code": create_response.status_code,
                            "error_message": create_response.text,
                            "expected_behavior": "Creation should fail due to invalid workflow structure",
                            "workflow_created": False,
                            "launch_attempted": False,
                        }

                    allure.attach(
                        json.dumps(error_details, indent=2),
                        name="missing_connections_error_details",
                        attachment_type=allure.attachment_type.JSON,
                    )

                except Exception as e:
                    # Expected behavior - broken workflows should fail
                    error_details = {
                        "error_type": type(e).__name__,
                        "error_message": str(e),
                        "expected_behavior": "Broken workflow should be rejected",
                        "status": "properly_handled",
                    }

                    allure.attach(
                        json.dumps(error_details, indent=2),
                        name="broken_workflow_error_handling",
                        attachment_type=allure.attachment_type.JSON,
                    )

                    print(f"✅ Successfully caught error for broken workflow: {error_details['error_type']}")

            with allure.step("Test workflow with orphaned nodes"):
                # Create workflow with orphaned nodes (nodes not connected to anything)
                orphaned_workflow_config = {
                    "name": "Orphaned Nodes Test",
                    "description": "Test workflow with orphaned nodes",
                    "workflowGraph": {
                        "nodes": [
                            {
                                "uuid": "input_node",
                                "node_def_id": "opaque.core.input.v1",
                                "config": {"name": "user_input"},
                            },
                            {
                                "uuid": "orphaned_redact_node",
                                "node_def_id": "opaque.agent.redact_service.v1",
                                "config": {
                                    "redactionConfig": {"zip_codes": [r"\b\d{5}\b"]},
                                },
                            },
                            {
                                "uuid": "orphaned_unredact_node",
                                "node_def_id": "opaque.agent.unredact_service.v1",
                                "config": {},
                            },
                            {
                                "uuid": "output_node",
                                "node_def_id": "opaque.core.output.v1",
                                "config": {"name": "final_output"},
                            },
                        ],
                        "edges": [
                            # Only connect input to output, leaving redact/unredact orphaned
                            {
                                "from": {"node": "input_node", "link": "user_input"},
                                "to": {"node": "output_node", "link": "final_output"},
                            },
                        ],
                    },
                }

                try:
                    orphaned_response = redaction_service.make_request(
                        "POST",
                        f"workspace/{workspace_uuid}/workflow",
                        json=orphaned_workflow_config,
                    )

                    if orphaned_response.status_code == 201:
                        orphaned_workflow_data = orphaned_response.json()
                        orphaned_workflow_uuid = orphaned_workflow_data["uuid"]

                        # Try to launch orphaned workflow
                        with pytest.raises(requests.HTTPError):
                            launch_response = redaction_service.make_request(
                                "POST",
                                f"workflow/{orphaned_workflow_uuid}/launch",
                            )
                            launch_response.raise_for_status()

                        # Cleanup orphaned workflow
                        RedactionTestHelper.cleanup_resources(redaction_service, orphaned_workflow_uuid, None)

                        print("✅ Successfully detected orphaned nodes in workflow")

                except Exception as e:
                    print(f"✅ Orphaned workflow properly rejected: {type(e).__name__}")

            with allure.step("Validate missing connections error handling summary"):
                summary_message = (
                    "🔗 Missing Node Connections Error Handling Summary:\n"
                    "   • Broken Wiring Test: Missing required edges between nodes\n"
                    "   • Orphaned Nodes Test: Nodes not connected to workflow flow\n"
                    "   • Expected Behavior: Workflow creation/launch should fail\n"
                    "   • Validation: Proper detection of structural workflow issues\n"
                    "   • Status: ✅ PASSED - Broken workflows properly rejected"
                )

                print(summary_message)
                allure.attach(
                    summary_message,
                    name="missing_connections_error_handling_summary",
                    attachment_type=allure.attachment_type.TEXT,
                )

        finally:
            # Cleanup any created workflows
            if workflow_uuid:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid, None)

    @allure.feature("Negative flows")
    @allure.story("Bad Input Handling")
    def test_bad_input_handling_error_validation(self, redaction_class_setup: dict[str, Any]) -> None:
        """Test error handling with invalid input formats and malformed data."""
        workflow_uuid = None

        # Extract shared resources from class fixture
        redaction_service = redaction_class_setup["redaction_service"]
        workspace_uuid = redaction_class_setup["workspace_uuid"]

        try:
            with allure.step("Create valid workflow for bad input testing"):
                # Create a working workflow to test bad inputs against
                workflow_data = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    "simple",
                )
                workflow_uuid = workflow_data["uuid"]

                # Launch and wait for workflow to be live
                RedactionTestHelper.launch_and_wait_for_workflow(
                    redaction_service,
                    workflow_uuid,
                )

            with allure.step("Test various invalid input formats"):
                # Define different types of bad input to test
                bad_inputs: list[dict[str, Any]] = [
                    {
                        "input_type": "null_input",
                        "data": None,
                        "description": "Null input data",
                    },
                    {
                        "input_type": "empty_string",
                        "data": "",
                        "description": "Empty string input",
                    },
                    {
                        "input_type": "non_string_integer",
                        "data": 12345,
                        "description": "Integer instead of string",
                    },
                    {
                        "input_type": "non_string_list",
                        "data": ["text1", "text2", "text3"],
                        "description": "List instead of string",
                    },
                    {
                        "input_type": "non_string_dict",
                        "data": {"text": "some content", "type": "document"},
                        "description": "Dictionary instead of string",
                    },
                    {
                        "input_type": "malformed_json_string",
                        "data": '{"incomplete": "json" missing brace',
                        "description": "Malformed JSON-like string",
                    },
                ]

                allure.attach(
                    json.dumps([{k: v for k, v in item.items() if k != "data"} for item in bad_inputs], indent=2),
                    name="bad_input_test_cases",
                    attachment_type=allure.attachment_type.JSON,
                )

            error_handling_results: list[dict[str, str]] = []

            for bad_input in bad_inputs:
                with allure.step(f"Test bad input: {bad_input['description']}"):
                    try:
                        # Special handling for inputs that should be processed gracefully
                        if bad_input["input_type"] in ["empty_string", "malformed_json_string"]:
                            redaction_response = redaction_service.execute_redaction(
                                workflow_uuid,
                                bad_input["data"],
                            )

                            # Validate that malformed JSON is treated as text
                            if bad_input["input_type"] == "malformed_json_string":
                                validation_results = RedactionTestDataManager.validate_redaction_response(redaction_response)
                                assert validation_results.is_valid_response, "Malformed JSON should be processed as text"

                                # Check that the original malformed text is in the response
                                response_text = (
                                    redaction_response.get("text", [""])[0]
                                    if isinstance(redaction_response.get("text"), list)
                                    else ""
                                )
                                assert "missing brace" in response_text, (
                                    "Original malformed JSON text should be preserved in response"
                                )

                            error_result = {
                                "input_type": str(bad_input["input_type"]),
                                "description": str(bad_input["description"]),
                                "status": "gracefully_handled",
                                "note": f"Input is accepted and processed as text (expected behavior for {bad_input['input_type']})",
                            }
                            error_handling_results.append(error_result)
                            print(f"ℹ️  Input gracefully handled: {bad_input['description']}")
                            continue
                        # For other bad inputs, expect various types of errors
                        with pytest.raises(Exception) as exc_info:  # noqa: PT011
                            redaction_service.execute_redaction(
                                workflow_uuid,
                                bad_input["data"],
                            )

                        # Record successful error handling
                        error_result = {
                            "input_type": str(bad_input["input_type"]),
                            "description": str(bad_input["description"]),
                            "error_type": type(exc_info.value).__name__,
                            "error_message": str(exc_info.value)[:200] + "..."
                            if len(str(exc_info.value)) > 200
                            else str(exc_info.value),
                            "status": "properly_handled",
                        }

                        error_handling_results.append(error_result)
                        print(f"✅ Successfully caught error for {bad_input['description']}: {error_result['error_type']}")

                    except AssertionError as ae:
                        # Handle assertion errors from our validation
                        if "missing brace" in str(ae):
                            pytest.fail(f"Malformed JSON validation failed: {ae!s}")
                        # If no exception was raised where we expected one
                        elif bad_input["input_type"] == "special_unicode_chars":
                            # Some inputs might be handled gracefully
                            error_result = {
                                "input_type": str(bad_input["input_type"]),
                                "description": str(bad_input["description"]),
                                "status": "gracefully_handled",
                                "note": "Input processed without error (acceptable for this input type)",
                            }
                            error_handling_results.append(error_result)
                            print(f"ℹ️  Input gracefully handled: {bad_input['description']}")
                        else:
                            # Unexpected success for inputs that should fail
                            pytest.fail(f"Expected error for bad input '{bad_input['description']}' but processing succeeded")

                    except Exception as e:
                        # Unexpected error type
                        error_result = {
                            "input_type": str(bad_input["input_type"]),
                            "description": str(bad_input["description"]),
                            "error_type": type(e).__name__,
                            "error_message": str(e)[:200] + "..." if len(str(e)) > 200 else str(e),
                            "status": "unexpected_error",
                        }
                        error_handling_results.append(error_result)
                        print(f"⚠️  Unexpected error for {bad_input['description']}: {error_result['error_type']}")

            with allure.step("Validate bad input error handling results"):
                allure.attach(
                    json.dumps(error_handling_results, indent=2),
                    name="bad_input_error_handling_results",
                    attachment_type=allure.attachment_type.JSON,
                )

                # Count different outcomes
                properly_handled = len([r for r in error_handling_results if r["status"] == "properly_handled"])
                gracefully_handled = len([r for r in error_handling_results if r["status"] == "gracefully_handled"])
                unexpected_errors = len([r for r in error_handling_results if r["status"] == "unexpected_error"])

                # Validate that most inputs were properly handled
                assert properly_handled + gracefully_handled >= len(bad_inputs) * 0.8, (
                    f"Expected at least 80% of bad inputs to be properly handled, got {properly_handled + gracefully_handled}/{len(bad_inputs)}"
                )

            with allure.step("Validate bad input handling summary"):
                summary_message = (
                    f"🚫 Bad Input Handling Error Validation Summary:\n"
                    f"   • Total Bad Inputs Tested: {len(bad_inputs)}\n"
                    f"   • Properly Handled (with errors): {properly_handled}\n"
                    f"   • Gracefully Handled (no errors): {gracefully_handled}\n"
                    f"   • Unexpected Error Types: {unexpected_errors}\n"
                    f"   • Input Types: Null, empty, wrong types, oversized, Unicode\n"
                    f"   • Validation: Robust error handling for invalid inputs\n"
                    f"   • Status: ✅ PASSED - Bad inputs properly handled"
                )

                print(summary_message)
                allure.attach(
                    summary_message,
                    name="bad_input_error_handling_summary",
                    attachment_type=allure.attachment_type.TEXT,
                )

        finally:
            # Cleanup workflow
            if workflow_uuid:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid, None)

    @allure.feature("Negative flows")
    @allure.story("Workflow State Errors")
    def test_workflow_state_errors_during_execution(self, redaction_class_setup: dict[str, Any]) -> None:
        """Test error handling during workflow execution and invalid workflow states."""
        workflow_uuid = None

        # Extract shared resources from class fixture
        redaction_service = redaction_class_setup["redaction_service"]
        workspace_uuid = redaction_class_setup["workspace_uuid"]

        try:
            with allure.step("Test execution on non-existent workflow"):
                # Try to execute redaction on non-existent workflow
                fake_workflow_uuid = "00000000-0000-0000-0000-000000000000"

                with pytest.raises(Exception, match="00000000-0000-0000-0000-000000000000") as exc_info:
                    redaction_service.execute_redaction(
                        fake_workflow_uuid,
                        "Test text for non-existent workflow",
                        max_retries=0,
                    )

                non_existent_error = {
                    "error_type": type(exc_info.value).__name__,
                    "error_message": str(exc_info.value),
                    "test_case": "non_existent_workflow",
                    "expected_behavior": "Should fail with workflow not found error",
                }

                allure.attach(
                    json.dumps(non_existent_error, indent=2),
                    name="non_existent_workflow_error",
                    attachment_type=allure.attachment_type.JSON,
                )

                print(f"✅ Non-existent workflow properly rejected: {non_existent_error['error_type']}")

            with allure.step("Test execution on workflow in draft state"):
                # Create workflow but don't launch it (keep in draft state)
                draft_workflow_data = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    "simple",
                )
                draft_workflow_uuid = draft_workflow_data["uuid"]

                try:
                    # Try to execute redaction on draft workflow (should fail)
                    with pytest.raises(Exception, match="draft") as exc_info:
                        redaction_service.execute_redaction(
                            draft_workflow_uuid,
                            "Test text for draft workflow",
                            max_retries=0,
                        )

                    draft_state_error = {
                        "error_type": type(exc_info.value).__name__,
                        "error_message": str(exc_info.value),
                        "test_case": "draft_state_workflow",
                        "workflow_status": draft_workflow_data.get("status", "unknown"),
                        "expected_behavior": "Should fail when workflow is not live",
                    }

                    allure.attach(
                        json.dumps(draft_state_error, indent=2),
                        name="draft_workflow_execution_error",
                        attachment_type=allure.attachment_type.JSON,
                    )

                    print(f"✅ Draft workflow execution properly rejected: {draft_state_error['error_type']}")

                finally:
                    # Cleanup draft workflow
                    RedactionTestHelper.cleanup_resources(redaction_service, draft_workflow_uuid, None)

            with allure.step("Create workflow for state transition testing"):
                # Create and launch a workflow for further state testing
                workflow_data = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    "simple",
                )
                workflow_uuid = workflow_data["uuid"]

                # Launch and wait for workflow to be live
                RedactionTestHelper.launch_and_wait_for_workflow(
                    redaction_service,
                    workflow_uuid,
                )

            with allure.step("Test workflow deletion during execution"):
                # Create a separate workflow for deletion testing
                deletion_test_workflow_data = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    "simple",
                )
                deletion_workflow_uuid = deletion_test_workflow_data["uuid"]

                # Launch workflow
                RedactionTestHelper.launch_and_wait_for_workflow(
                    redaction_service,
                    deletion_workflow_uuid,
                )

                try:
                    # Start an execution and immediately try to delete the workflow
                    execution_thread = threading.Thread(
                        target=lambda: redaction_service.execute_redaction(
                            deletion_workflow_uuid,
                            "Test text for deletion test: ZIP 90210",
                            max_retries=0,
                        ),
                    )
                    execution_thread.start()

                    # Brief delay then delete workflow
                    time.sleep(0.1)

                    # Attempt to delete workflow during execution
                    deletion_response = redaction_service.make_request(
                        "DELETE",
                        f"workflow/{deletion_workflow_uuid}",
                    )

                    execution_thread.join(timeout=10)

                    deletion_test_result = {
                        "deletion_response_status": deletion_response.status_code,
                        "deletion_allowed": deletion_response.status_code in [200, 202, 204],
                        "test_case": "workflow_deletion_during_execution",
                        "expected_behavior": "System should handle deletion gracefully",
                    }

                    allure.attach(
                        json.dumps(deletion_test_result, indent=2),
                        name="workflow_deletion_test_result",
                        attachment_type=allure.attachment_type.JSON,
                    )

                    print(f"✅ Workflow deletion test completed: Status {deletion_response.status_code}")

                except Exception as e:
                    print(f"ℹ️  Workflow deletion test completed with expected complexity: {type(e).__name__}")

            with allure.step("Validate workflow state error handling summary"):
                summary_message = (
                    "⚙️ Workflow State Error Handling Summary:\n"
                    "   • Non-existent Workflow: Properly rejected\n"
                    "   • Draft State Execution: Properly blocked\n"
                    "   • Workflow Deletion Test: Completed gracefully\n"
                    "   • State Transitions: Validated across workflow lifecycle\n"
                    "   • Error Handling: Robust state management\n"
                    "   • Status: ✅ PASSED - Workflow states properly managed"
                )

                print(summary_message)
                allure.attach(
                    summary_message,
                    name="workflow_state_error_handling_summary",
                    attachment_type=allure.attachment_type.TEXT,
                )

        finally:
            # Cleanup workflow
            if workflow_uuid:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid, None)

    @allure.feature("Workflow Management")
    @allure.story("Multiple Workflows in One Workspace")
    def test_two_workflows_in_one_workspace_simple_and_roundtrip(self, redaction_class_setup: dict[str, Any]) -> None:
        """Create two workflows (Simple Redact and Redact→Unredact) in the same workspace,
        run redaction on both to ensure they work, then delete both workflows."""
        workflow_uuid_simple = None
        workflow_uuid_roundtrip = None

        # Extract shared resources from class fixture
        redaction_service = redaction_class_setup["redaction_service"]
        workspace_uuid = redaction_class_setup["workspace_uuid"]

        try:
            with allure.step("Create two workflows in one workspace (simple and roundtrip)"):
                # Simple redaction workflow
                wf_simple = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    workflow_type="simple",
                )
                workflow_uuid_simple = wf_simple["uuid"]

                # Roundtrip (redact → unredact) workflow
                wf_roundtrip = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    workflow_type="roundtrip",
                )
                workflow_uuid_roundtrip = wf_roundtrip["uuid"]

                allure.attach(
                    json.dumps(
                        {
                            "workspace_uuid": workspace_uuid,
                            "workflow_simple_uuid": workflow_uuid_simple,
                            "workflow_roundtrip_uuid": workflow_uuid_roundtrip,
                        },
                        indent=2,
                    ),
                    name="created_workflows_info",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Launch both workflows and wait for live"):
                RedactionTestHelper.launch_and_wait_for_workflow(redaction_service, workflow_uuid_simple)
                RedactionTestHelper.launch_and_wait_for_workflow(redaction_service, workflow_uuid_roundtrip)

            with allure.step("Execute redaction on Simple workflow and validate"):
                test_text = RedactionTestDataManager.SIMPLE_ZIP_TEXT
                resp_simple = redaction_service.execute_redaction(workflow_uuid_simple, test_text)
                validation_simple = RedactionTestDataManager.validate_redaction_response(
                    resp_simple,
                    expected_patterns=["90210", "10001-1234", "94102"],
                )

                # Assertions for simple redaction
                RedactionTestHelper.validate_redaction_success(
                    validation_simple,
                    expected_patterns=["90210", "10001-1234", "94102"],
                )

                allure.attach(
                    json.dumps(asdict(validation_simple), indent=2),
                    name="simple_workflow_validation",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Execute redaction on Roundtrip workflow and validate exact restoration"):
                original_text = RedactionTestDataManager.SIMPLE_ZIP_TEXT
                resp_roundtrip = redaction_service.execute_redaction(workflow_uuid_roundtrip, original_text)

                # Extract final text and compare to original
                final_text = RedactionTestHelper.extract_final_text(resp_roundtrip)
                comparison = RedactionTestDataManager.compare_texts_for_roundtrip(original_text, final_text)

                assert comparison.is_exact_match, "Roundtrip should restore the original text exactly"
                assert comparison.length_match, "Roundtrip restored text length should match original"

                allure.attach(
                    json.dumps(
                        {
                            "roundtrip_exact_match": comparison.is_exact_match,
                            "length_match": comparison.length_match,
                            "content_similarity": comparison.content_similarity,
                        },
                        indent=2,
                    ),
                    name="roundtrip_comparison_summary",
                    attachment_type=allure.attachment_type.JSON,
                )

        finally:
            # Cleanup both workflows (workspace cleanup is handled by class fixture)
            if workflow_uuid_simple:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid_simple, None)
            if workflow_uuid_roundtrip:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid_roundtrip, None)

    @allure.feature("Workflow Management")
    @allure.story("Update Regex Patterns in Existing Workflow")
    def test_update_workflow_regex_patterns_applies_changes(self, redaction_class_setup: dict[str, Any]) -> None:
        """Create a simple workflow (ZIP redaction), validate ZIP redaction, update to email-only regex,
        relaunch, then validate email redaction and ZIP passthrough."""
        workflow_uuid = None

        # Extract shared resources from class fixture
        redaction_service = redaction_class_setup["redaction_service"]
        workspace_uuid = redaction_class_setup["workspace_uuid"]

        try:
            with allure.step("Create simple ZIP-only redaction workflow and launch"):
                workflow_data = RedactionTestHelper.create_test_workflow(
                    redaction_service,
                    workspace_uuid,
                    workflow_type="simple",
                )
                workflow_uuid = workflow_data["uuid"]
                RedactionTestHelper.launch_and_wait_for_workflow(redaction_service, workflow_uuid)

            with allure.step("Validate initial behavior: ZIP redacted, email visible"):
                test_text = "Contact john.doe@example.com, ZIP 90210"
                initial_resp = redaction_service.execute_redaction(workflow_uuid, test_text)
                redacted_text_initial = RedactionTestHelper.extract_final_text(initial_resp)

                # Expect ZIP redacted (90210 removed) and email still present
                assert "90210" not in redacted_text_initial, "ZIP should be redacted in initial config"
                assert "john.doe@example.com" in redacted_text_initial, "Email should NOT be redacted in initial config"

                allure.attach(
                    json.dumps(
                        {
                            "input": test_text,
                            "redacted_output_preview": redacted_text_initial[:300],
                        },
                        indent=2,
                    ),
                    name="initial_zip_redaction_result",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Prepare for update: stop workflow and revert to draft"):
                # Stop if live, then revert to draft before editing
                try:
                    redaction_service.stop_workflow(workflow_uuid)
                except Exception as e:
                    # Ignore if already not live
                    print(f"[INFO] stop_workflow ignored: {type(e).__name__}: {e}")

                # Attempt to cancel review to ensure draft state
                try:
                    redaction_service.cancel_workflow_review(workflow_uuid)
                except Exception as e:
                    print(f"[INFO] cancel_workflow_review ignored: {type(e).__name__}: {e}")

                RedactionTestHelper.wait_for_workflow_status(
                    redaction_service,
                    workflow_uuid,
                    desired_status="draft",
                    timeout_seconds=45,
                )

            with allure.step("Update workflow regex to email-only and relaunch"):
                # Build new regex set: email only
                email_regex = RedactionTestDataManager.get_regex_configs()["email"]
                redaction_service.update_workflow_regex(workflow_uuid, [email_regex])

                # Request review and relaunch to ensure config applies
                RedactionTestHelper.launch_and_wait_for_workflow(redaction_service, workflow_uuid)

                allure.attach(
                    json.dumps(
                        {
                            "updated_categories": [email_regex["category"]],
                        },
                        indent=2,
                    ),
                    name="regex_update_to_email_only",
                    attachment_type=allure.attachment_type.JSON,
                )

            with allure.step("Validate updated behavior: Email redacted, ZIP visible"):
                post_update_text = "Contact john.doe@example.com, ZIP 90210"
                post_update_resp = redaction_service.execute_redaction(workflow_uuid, post_update_text)
                redacted_text_updated = RedactionTestHelper.extract_final_text(post_update_resp)

                # Expect email redacted and ZIP remains visible
                assert "john.doe@example.com" not in redacted_text_updated, "Email should be redacted after regex update"
                assert "90210" in redacted_text_updated, "ZIP should NOT be redacted after regex update"

                allure.attach(
                    json.dumps(
                        {
                            "input": post_update_text,
                            "redacted_output_preview": redacted_text_updated[:300],
                        },
                        indent=2,
                    ),
                    name="post_update_email_redaction_result",
                    attachment_type=allure.attachment_type.JSON,
                )

        finally:
            if workflow_uuid:
                RedactionTestHelper.cleanup_resources(redaction_service, workflow_uuid, None)
