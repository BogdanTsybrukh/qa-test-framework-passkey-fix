"""
Test data manager for Redaction Service testing with various PII patterns and validation.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RedactionTestCase:
    """Test case configuration for redaction testing."""

    name: str
    input_text: str
    regex_config: dict[str, str]
    expected_patterns: list[str]
    description: str


class RedactionTestDataManager:
    """Manager for redaction test data and validation."""

    # Sample text with multiple PII types for comprehensive testing
    COMPREHENSIVE_PII_TEXT = """My public IP address is 203.0.113.100, and I regularly connect using my home IP address, which is 192.168.0.105.

Hi, my name is John Doe. My Social Security Number is 123-45-6789. You can contact me at john.doe@example.com or on my mobile number (123) 456-7890. I recently moved to 90210-1234, Beverly Hills, CA. If needed, you can send me an IMEI number: 35-209900-176148-1 or reach out at my alternative email address: john.d@example.co.uk.
I sometimes use the username:admin123 and the password=Pa$$w0rd123! for accounts, but please don't store them.
I often access the internet using IP address 192.168.0.1, and my MAC address is 00:1A:2B:3C:4D:5E accurately.
My credit card number is 4111 1111 1111 1111, and you can find my geographic location at 34°03'29"N 118°14'51"W. If you prefer, you can reach me on my international phone number +44 7911 123456. I also use the public IPv4 address 203.0.113.195 for work.

Hello, I'm Jane Smith, and my Social Security Number is 987-65-4321. You can reach me via email at jane.smith@example.com or at my alternative email address jsmith123@domain.co.uk. My phone number is +1 (555) 789-1234, but you can also contact me internationally at +44 20 7946 0958. My home address is 4567 Sunset Blvd, Apt 101, Los Angeles, CA, 90210-1234. For payment, you can use my credit card number 5105 1051 0510 5100, or contact me via my public IPv4 address 198.51.100.42.
If you need more details, my IP address is 172.16.254.1 and my MAC address is AA:BB:CC:DD:EE:FF accurately. My Japanese phone number is +81 90-1234-5678, and my IMEI number is 49-015420-323751-7. Also, please note my access token: 5f2f5e1c3b424ff8.
For additional services, you can send a fax to +1-310-555-1212, and here's my geographic location: 37°48'55"N 122°24'30"W. I often log in using the username: jsmith456 and the password=Super$ecurePass123. My personal device can be located at the geolocation coordinates 40°44'54"N 73°59'09"W precisely. Lastly, my Social Security Number is 876-54-3210 for another account."""

    # Simple test text with just ZIP codes
    SIMPLE_ZIP_TEXT = "I live in 90210 and work in 10001-1234. Sometimes I visit 94102."

    # Text with no PII for negative testing
    NO_PII_TEXT = "This is a simple text with no personally identifiable information. It contains regular words and numbers like 1,2,3,4 but nothing that should be redacted based on our patterns."

    # spellchecker-off
    # Comprehensive test data for performance testing
    PERFORMANCE_BASE_TEXT = """My public IP address is 203.0.113.100, and I regularly connect using my home IP address, which is 192.168.0.105.

Hi, my name is John Doe. My Social Security Number is 123-45-6789. You can contact me at john.doe@example.com or on my mobile number (123) 456-7890. I recently moved to 90210-1234, Beverly Hills, CA. If needed, you can send me an IMEI number: 35-209900-176148-1 or reach out at my alternative email address: john.d@example.co.uk.
I sometimes use the username:admin123 and the password=Pa$$w0rd123! for accounts, but please don't store them.
I often access the internet using IP address 192.168.0.1, and my MAC address is 00:1A:2B:3C:4D:5E accurately.
My credit card number is 4111 1111 1111 1111, and you can find my geographic location at 34°03'29"N 118°14'51"W. If you prefer, you can reach me on my international phone number +44 7911 123456. I also use the public IPv4 address 203.0.113.195 for work.

Hello, I'm Jane Smith, and my Social Security Number is 987-65-4321. You can reach me via email at jane.smith@example.com or at my alternative email address jsmith123@domain.co.uk. My phone number is +1 (555) 789-1234, but you can also contact me internationally at +44 20 7946 0958. My home address is 4567 Sunset Blvd, Apt 101, Los Angeles, CA, 90210-1234. For payment, you can use my credit card number 5105 1051 0510 5100, or contact me via my public IPv4 address 198.51.100.42.
If you need more details, my IP address is 172.16.254.1 and my MAC address is AA:BB:CC:DD:EE:FF accurately. My Japanese phone number is +81 90-1234-5678, and my IMEI number is 49-015420-323751-7. Also, please note my access token: 5f2f5e1c3b424ff8.
For additional services, you can send a fax to +1-310-555-1212, and here's my geographic location: 37°48'55"N 122°24'30"W. I often log in using the username: jsmith456 and the password=Super$ecurePass123. My personal device can be located at the geolocation coordinates 40°44'54"N 73°59'09"W precisely. Lastly, my Social Security Number is 876-54-3210 for another account.

Hello, my name is Robert Johnson. My Social Security Number is 123-45-6789. You can reach me at robert.johnson@email.com or on my mobile phone at +1 (987) 654-3210. I live at 789 West Street, Springfield, IL 62704. You can use my credit card number 4111 1111 1111 1111 for the transaction. If you need access to my system, my IP address is 192.168.1.100 and my MAC address is 01:23:45:67:89:00 exactly. Also, here's my IMEI: 35-678901-234567-8. If required, you can track my device's location at 48°51'30"N 2°17'40"E precisely.

Hi, my name is Alice Thompson. My Social Security Number is 234-56-7890. You can reach me via email at alice.thompson@gmail.com or on my work email alice@corporate.co. For phone calls, you can contact me at +1 (234) 567-8901 or my UK number +44 20 7946 0958. I recently moved to 1234 Maple Street, Apartment 5B, Chicago, IL 60611.
For transactions, feel free to use my credit card number 5105 1051 0510 5100. My public IP address is 203.0.113.100, and I regularly connect using my home IP address, which is 192.168.0.105. The MAC address of my personal laptop is AB:CD:EF:12:34:56 exactly. If required, you can also track my IMEI number: 35-123456-654321-7.
Lastly, if you need to know my location, I was recently at 35°40'30"N 139°45'00"E in New York City.

Hi, my name is Johnathan Doe. My Social Security Number is 123-45-6789. You can contact me via email at john.doe@example.com, or at my alternative email address doe.john@domain.co.uk. My home address is 456 Elm Street, Apt 12C, Springfield, IL 62704. You can reach me by phone at +1 (312) 555-7890, or at my international number +44 20 7946 0958. If necessary, you can also call my Japanese number +81 90-1234-5678. I recently updated my IMEI to 35-123456-789012-3, and my credit card number is 4111 1111 1111 1111. For additional security, I often access my accounts from the public IP address 10.0.0.254 or my home IP address 192.168.1.100. My MAC address is 00:1A:2B:3C:4D:5E accurately, and I use the username: johnDoe99 with the password=Str0ngP@ssword! for most of my online accounts. If you need to verify any transactions, here's my access token: 1CC853A067ba02Fc. My geographic location is 51°30'30"N 0°07'32"W in San Francisco, CA, and I use a fax machine at +1-415-555-1234. My device's geolocation coordinates are 51°30'30"N 0°07'32"W, and my Social Security Number for another account is 987-65-4321. I sometimes send sensitive documents via email, and my public IPv4 address when using public networks is 198.51.100.42.
Also, please note that my MAC address for another device is AA:BB:CC:DD:EE precisely."""
    # spellchecker-on

    @classmethod
    def get_regex_configs(cls) -> dict[str, dict[str, str]]:
        """Get predefined regex configurations for testing."""
        return {
            "zip_code": {
                "regex_pattern": "\\b\\d{5}(?:-\\d{4})?\\b",
                "category": "Zip Code",
            },
            "email": {
                "regex_pattern": "[\\w.-]+@[\\w.-]+\\.[\\w.-]+",
                "category": "Email (Generative AI)",
            },
            "phone_na": {
                "regex_pattern": "(?<=^|\\s)(?:\\+1[-.\\ s]?)?(?:\\(?\\d{3}\\)?[-.\\ s]?)\\d{3}[-.\\ s]?\\d{4}(?:$|\\s)",
                "category": "Phone Number NA (Generative AI)",
            },
            "ssn": {
                "regex_pattern": "\\b(?!666|000|9\\d{2})\\d{3}-(?!00)\\d{2}-(?!0{4})\\d{4}\\b",
                "category": "Social Security Number",
            },
            "credit_card": {
                "regex_pattern": "\\b(?:4[0-9]{3}|3[47][0-9]{2}|6(?:011|5[0-9]{2})|3(?:0[0-5]|[68][0-9])[0-9]|5[1-5][0-9]{2}|222[1-9]|22[3-9][0-9]|2[3-6][0-9]{2}|27[01][0-9]|2720)(\\s)?[0-9]{4,6}(\\s)?[0-9]{4,5}(\\s)?[0-9]{0,4}\\b",
                "category": "Credit card",
            },
            "ipv4": {
                "regex_pattern": "\\b((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)(\\.|$)){4}\\b",
                "category": "IPv4",
            },
            "mac_address": {
                "regex_pattern": "(?![:\\-\\.])\\b[\\dA-Fa-f]{2}(?:([\\-:\\.])(?:[\\dA-Fa-f]{2}\\1){4}[\\dA-Fa-f]{2}(?:(?:\\1[\\dA-Fa-f]{2}){2})?|(?=.{0,15}[A-Fa-f].{0,15})(?=.{0,15}\\d.{0,15})[\\dA-Fa-f](?:\\.[\\dA-Fa-f]{3}(?:\\.[\\dA-Fa-f]{3}){2}|[\\dA-Fa-f](?:\\:[\\dA-Fa-f]{4}){3}))\\b(?![:\\-\\.])",
                "category": "MAC Address",
            },
        }

    @classmethod
    def get_multi_pattern_config(cls) -> list[dict[str, str]]:
        """Get configuration for multiple patterns testing."""
        configs = cls.get_regex_configs()
        return [
            configs["zip_code"],
            configs["email"],
            configs["phone_na"],
            configs["ssn"],
            configs["credit_card"],
            configs["ipv4"],
        ]

    @classmethod
    def generate_large_text(cls, size_mb: int) -> str:
        """Generate large text for performance testing."""
        # Use the comprehensive PII text as a base and repeat it
        base_text = cls.COMPREHENSIVE_PII_TEXT
        base_size = len(base_text.encode("utf-8"))
        target_size = size_mb * 1024 * 1024  # Convert MB to bytes

        # Calculate how many repetitions we need
        repetitions = (target_size // base_size) + 1

        # Create large text by repeating base text
        large_text = (base_text + "\n\n") * repetitions

        # Trim to approximately the target size
        return large_text[:target_size]

    @dataclass
    class ValidationResults:
        is_valid_response: bool = False
        has_redacted_content: bool = False
        redacted_text_present: bool = False
        redactions_metadata_present: bool = False
        expected_patterns_redacted: bool = False
        response_structure: dict[str, Any] = field(default_factory=dict[str, Any])
        redacted_text: str = ""
        redactions: list[str] = field(default_factory=list[str])
        validation_errors: list[str] = field(default_factory=list[str])

    @classmethod
    def validate_redaction_response(
        cls,
        response: dict[str, Any],
        expected_patterns: list[str] | None = None,
    ) -> ValidationResults:
        """Validate the redaction response structure and content."""
        validation_results = cls.ValidationResults()

        try:
            validation_results.response_structure = {
                "keys": list(response.keys()),
                "response_type": type(response).__name__,
            }

            # Check for redacted text in various possible keys
            possible_text_keys = ["text", "redacted", "results", "response"]
            redacted_text = None

            for key in possible_text_keys:
                if key in response:
                    redacted_text = response[key]
                    validation_results.redacted_text_present = True
                    break

            if redacted_text:
                validation_results.redacted_text = redacted_text
                validation_results.has_redacted_content = True

            # Check for redactions metadata
            possible_redaction_keys = ["redactions", "metadata", "redaction_info"]
            for key in possible_redaction_keys:
                if key in response:
                    validation_results.redactions = response[key]
                    validation_results.redactions_metadata_present = True
                    break

            # If expected patterns are provided, check if they were redacted
            if expected_patterns and redacted_text:
                redacted_patterns = 0
                for pattern in expected_patterns:
                    if pattern not in str(redacted_text):  # Pattern should be redacted (not present in output)
                        redacted_patterns += 1

                validation_results.expected_patterns_redacted = redacted_patterns > 0

            validation_results.is_valid_response = (
                validation_results.redacted_text_present or validation_results.redactions_metadata_present
            )

        except Exception as e:
            validation_results.validation_errors.append(f"Validation error: {e!s}")

        return validation_results

    @dataclass
    class ComparisonResult:
        is_exact_match: bool = False
        length_match: bool = False
        content_similarity: float = 0.0
        differences: list[str] = field(default_factory=list[str])
        original_length: int = 0
        unredacted_length: int = 0

    @classmethod
    def compare_texts_for_roundtrip(cls, original: str, unredacted: str) -> ComparisonResult:
        """Compare original and unredacted texts for roundtrip validation."""
        comparison_result = cls.ComparisonResult(
            original_length=len(original),
            unredacted_length=len(unredacted),
        )

        if not unredacted:
            comparison_result.differences.append("Unredacted text is empty or None")
            return comparison_result

        # Check exact match
        comparison_result.is_exact_match = original == unredacted
        comparison_result.length_match = len(original) == len(unredacted)

        # Calculate basic similarity (simple character-by-character comparison)
        if len(original) > 0:
            matching_chars = sum(1 for a, b in zip(original, unredacted, strict=False) if a == b)
            max_length = max(len(original), len(unredacted))
            comparison_result.content_similarity = matching_chars / max_length

        # Identify differences if not exact match
        if not comparison_result.is_exact_match:
            # Find character-level differences (simple implementation)
            min_length = min(len(original), len(unredacted))
            for i in range(min_length):
                if original[i] != unredacted[i]:
                    comparison_result.differences.append(f"Difference at position {i}: '{original[i]}' vs '{unredacted[i]}'")
                    if len(comparison_result.differences) >= 10:  # Limit to first 10 differences
                        comparison_result.differences.append("... (more differences truncated)")
                        break

            if len(original) != len(unredacted):
                comparison_result.differences.append(f"Length difference: original={len(original)}, unredacted={len(unredacted)}")

        return comparison_result

    @classmethod
    def get_comprehensive_performance_regex_config(cls) -> list[dict[str, str]]:
        """Get comprehensive regex configuration for performance testing with all patterns."""
        return [
            {
                "category": "Zip Code",
                "regex_pattern": "\\b\\d{5}(?:-\\d{4})?\\b",
            },
            {
                "category": "Credit Card (Generative AI)",
                "regex_pattern": "(\\b(?:4[0-9]{12}(?:[0-9]{3})?|[25][1-7][0-9]{14}|6(?:011|5[0-9][0-9])[0-9]{12}|3[47][0-9]{13}|3(?:0[0-5]|[68][0-9])[0-9]{11}|(?:2131|1800|35\\d{3})\\d{11})\\b)|(\\b[0-9]{4}([ -]?[0-9]{4}){3}\\b)",
            },
            {
                "category": "IP Address (Generative AI)",
                "regex_pattern": "\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}",
            },
            {
                "category": "Phone Number NA (Generative AI)",
                "regex_pattern": "(?<=^|\\s)(?:\\+1[-.\\s]?)?(?:\\(?\\d{3}\\)?[-.\\s]?)\\d{3}[-.\\s]?\\d{4}(?:$|\\s)",
            },
            {
                "category": "Email (Generative AI)",
                "regex_pattern": "[\\w.-]+@[\\w.-]+\\.[\\w.-]+",
            },
            {
                "category": "Phone Number GB (Generative AI)",
                "regex_pattern": "\\b\\s*(([+]\\s?\\d[-\\s]?\\d|0)?\\s?\\d([-\\s]?\\d){9}|[(]\\s?\\d([-\\s]?\\d)+\\s*[)]([-\\s]?\\d)+)\\s*\\b",
            },
            {
                "category": "IPv4",
                "regex_pattern": "\\b((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)(\\.|$)){4}\\b",
            },
            {
                "category": "worldwide phone number",
                "regex_pattern": "\\b/\\+?\\d{1,4}?[-.\\s]?\\(?\\d{1,3}?\\)?[-.\\s]?\\d{1,4}[-.\\s]?\\d{1,4}[-.\\s]?\\d{1,9}\\b",
            },
            {
                "category": "Phone Number NZ (Generative AI)",
                "regex_pattern": "(?<!\\b\\d{2}-\\d{6}-\\d{6}-\\d\\b)(\\(?([0-9]{2})\\)?([ .-]?)([0-9]{2})([ .-]?)([0-9]{3})([ .-]?)([0-9]{3})|\\(?([0-9]{2})\\)?([ .-]?)([0-9]{3})([ .-]?)([0-9]{3})([ .-]?)([0-9]{3})|\\(?([0-9]{2})\\)?([ .-]?)([0-9]{2})([ .-]?)([0-9]{4})([ .-]?)([0-9]{3})|([0-9]{2})\\)?([ .-]?)([0-9]{7}))(?=\\b|\\s|$)(?!-\\d{1,6})",
            },
            {
                "category": "Social Security Number (Generative AI)",
                "regex_pattern": "\\d{3}\\-\\d{2}\\-\\d{4}",
            },
            {
                "category": "IMEI",
                "regex_pattern": "\\b(?!\\-|\\.)\\b\\d{2}([\\- \\t/]?)\\d{6}\\1\\d{6}\\1\\d\\b(?!\\-|\\.\\d)\\b",
            },
            {
                "category": "Credit card",
                "regex_pattern": "\\b(?:4[0-9]{3}|3[47][0-9]{2}|6(?:011|5[0-9]{2})|3(?:0[0-5]|[68][0-9])[0-9]|5[1-5][0-9]{2}|222[1-9]|22[3-9][0-9]|2[3-6][0-9]{2}|27[01][0-9]|2720)(\\s)?[0-9]{4,6}(\\s)?[0-9]{4,5}(\\s)?[0-9]{0,4}\\b",
            },
            {
                "category": "Social Security Number",
                "regex_pattern": "\\b(?!666|000|9\\d{2})\\d{3}-(?!00)\\d{2}-(?!0{4})\\d{4}\\b",
            },
            {
                "category": "Email For GenAI",
                "regex_pattern": "\\b([a-zA-Z0-9!#$%&'*+/=?^_`{|.}~-]+@(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?\\.)+[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?)\\b",
            },
            {
                "category": "Public IPv4 Address",
                "regex_pattern": "\\b(?!(?:\\d\\.){3}\\d|10\\.|172\\.(?:1[6-9]|2[0-9]|3[0-1])\\.|192\\.168\\.)(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\.(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\.(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\.(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\b",
            },
            {
                "category": "Japanese Phone Number",
                "regex_pattern": "\\b[\\+]?[0-9]{2,4}-?([0-9]{2,4}-)?[0-9]{2,4}-?[0-9]{3,4}\\b",
            },
            {
                "category": "IP",
                "regex_pattern": "\\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)|(?:[a-f0-9]{1,4}::?)+[a-f0-9]{0,4}%[a-zA-Z0-9]+|(?:(?!:)\\b(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3}):(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3}):(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3}):(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3}):(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3}):(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3}):(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3}):(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})\\b(?![\\.:][\\d:a-zA-Z])|:(?![\\da-zA-Z:]))|:(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})\\b(?![\\.:][\\d:a-zA-Z])|(?![\\da-zA-Z:])))|:(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})\\b(?![\\.:][\\d:a-zA-Z])|\\b(?![\\.:][\\d:a-zA-Z])))|(?![\\da-zA-Z:])))|:(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})\\b(?![\\.:][\\d:a-zA-Z])|\\b(?![\\.:][\\d:a-zA-Z]))|(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z]))|\\b(?![\\.:][\\d:a-zA-Z]))|(?![\\da-zA-Z:])))|:(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})\\b(?![\\.:][\\d:a-zA-Z])|\\b(?![\\.:][\\d:a-zA-Z]))|(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z]))|\\b(?![\\.:][\\d:a-zA-Z]))|(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z]))|\\b(?![\\.:][\\d:a-zA-Z]))|(?![\\da-zA-Z:])))|:(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})\\b(?![\\.:][\\d:a-zA-Z])|\\b(?![\\.:][\\d:a-zA-Z])))|\\b(?![\\.:][\\d:a-zA-Z])))|\\b(?![\\.:][\\d:a-zA-Z])))|\\b(?![\\.:][\\d:a-zA-Z])))|(?![\\da-zA-Z:])))|:(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})\\b(?![\\.:][\\d:a-zA-Z])|\\b(?![\\.:][\\d:a-zA-Z]))|(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z]))|\\b(?![\\.:][\\d:a-zA-Z]))|(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z]))|\\b(?![\\.:][\\d:a-zA-Z])))|\\b(?![\\.:][\\d:a-zA-Z]))))))|::(?![\\da-zA-Z:]::)(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:(?:(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\.){3}(?:0|1\\d{0,2}|2(?:[0-4]\\d?|5[0-5]?|[6-9])?|[3-9]\\d?)\\b(?![\\.:][\\d:a-zA-Z])|(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3})(?::(?:0(?:[\\da-fA-F]{3})?|[1-9a-fA-F][\\da-fA-F]{0,3}))?))?))?))?))?)))\\b(?![\\.:][\\d:a-zA-Z]))\\b",
            },
            {
                "category": "Phone",
                "regex_pattern": "\\b\\+?\\d{0,4}[-\\s\\.]?[(]?\\d{1,4}[)]?[-\\s\\.]?\\d{2,4}[-\\s\\.]?\\d{1,4}[-\\s\\.]?\\d{3,6}\\b",
            },
            {
                "category": "Explicit Username Password",
                "regex_pattern": "(?:([uU][sS][Ee][Rr][Nn][Aa][Mm][eE]|[Uu][Ss][Uu][Aa][Rr][Ii][Oo]|[Uu][sS][Ee][Rr]\\s?[Ii][Dd]|[Uu][Ss][Ee][Rr])\\s?[=:-]+\\s?)[^\\s]+",
            },
            {
                "category": "Explicit Password",
                "regex_pattern": "\\b(?:(?:[Cc]ontrase[nÑñ]as?|[Pp](?:[aA][sS](?:[sS](?:[\\s_\\-]?phrases?|[wW](?:[Dd]|[oO][rR][dD][sS]?))?|[wW][Dd])|[wW][dD]?))[=:\\s]*([iI][sS]|[aA][Rr][eE])?\\s?[=:-]+\\s?)([\\w!@#$%^&*()_+{}\\[\\]:;\"'<>,.?\\\\|-]+?)(?=\\s|$)",
            },
            {
                "category": "Tokens",
                "regex_pattern": "\\b(\\'|\\\")?(\\s)*([Aa]ccess|[Ee]ncryption|[Aa]pplication|[oO][aA]uth|[cC]lient|[cC]ode|[cC]onsumer|[sS]ecret|[tT]oken|[kK]ey|[aA][pP][iI])+[\\s_\\-]*([Ss]ecret|[Tt]oken|[Kk]ey|)*[s]?[\\s_\\-]*(:|is|are)?\\s*[0-9a-fA-F]{16,}(\\'|\\\")?\\b",  # spellchecker:disable-line
            },
            {
                "category": "Geographic Data",
                "regex_pattern": "(?:[SNsn]?[\\s]?[\\+-]?\\d{1,3}(?:(?:([d°:]\\s?)\\d{1,3}(?:\\.\\d{1,6})?(?:([m'′:]\\s?)(?:\\d{1,3}(?:\\.\\d{1,6})?(s|\"|″)?)?)?)|(?:(?:[\\.,]\\d)\\d{1,7}([d°])?))\\s?[SNsn]?(?:,| |,|(\\s)?and )[EWew]?[\\s]?[\\+-]?\\d{1,3}(?:(?:\\1\\d{1,3}(?:\\.\\d{1,6})?(?:\\2(?:\\d{1,3}(?:\\.\\d{1,6})?\\3?)?)?)|(?:(?:[\\.,]\\d)\\d{1,7}\\4?))\\s?[EWew]?)",  # spellchecker:disable-line
            },
            {
                "category": "MAC Address",
                "regex_pattern": "(?![:\\-\\.])\\b[\\dA-Fa-f]{2}(?:([\\-:\\.])(?:[\\dA-Fa-f]{2}\\1){4}[\\dA-Fa-f]{2}(?:(?:\\1[\\dA-Fa-f]{2}){2})?|(?=.{0,15}[A-Fa-f].{0,15})(?=.{0,15}\\d.{0,15})[\\dA-Fa-f](?:\\.[\\dA-Fa-f]{3}(?:\\.[\\dA-Fa-f]{3}){2}|[\\dA-Fa-f](?:\\:[\\dA-Fa-f]{4}){3}))\\b(?![:\\-\\.])",
            },
            {
                "category": "Geolocation Near Term",
                "regex_pattern": "(?:(?:[\\+\\-]|\\b)[0-8]\\d?(?:°\\s{0,3}[0-5]\\d?(?:\\s{0,3}['′](?:\\s{0,3}[0-5]\\d?(?:\\.\\d{1,4})?\\s{0,3}(?:[″\"]|['′]{2}))?(?:\\s{0,3}[NSns]\\.?)?(?:.|[\\r\\n]){0,100}?(?:0(?:\\d\\d?)?|1(?:[0-7]\\d?|[89])?|[2-9]\\d?)°\\s{0,3}[0-5]\\d?\\s{0,3}['′](?:\\s{0,3}[0-5]\\d?(?:\\.\\d{1,4})?(?:\\s{0,3}(?:[″\"]|['′]{2}))?)?(?:\\s{0,3}[EWew](?:\\.|\\b))?|\\.\\d{1,6}\\s{0,3}['′]\\s{0,3}[NSns]\\.?(?:.|[\\r\\n]){0,100}?(?:0(?:\\d\\d?)?|1(?:[0-7]\\d?|[89])?|[2-9]\\d?)°\\s{0,3}[0-5]\\d?\\.\\d{1,6}\\s{0,3}['′]\\s{0,3}[EWew](?:\\.|\\b))|\\.\\d{3,6}°?(?:\\s{0,3}[NSns]\\.?)?(?:.|[\\r\\n]){0,100}?(?:0(?:\\d\\d?)?|1(?:[0-7]\\d?|[89])?|[2-9]\\d?)\\.\\d{3,6}°?(?:\\s{0,3}[EWew](?:\\.|\\b))?)|\\b[NSns]\\.?\\s{0,3}[0-8]\\d?(?:°\\s{0,3}[0-5]\\d?(?:\\s{0,3}['′](?:\\s{0,3}[0-5]\\d?(?:\\.\\d{1,4})?\\s{0,3}(?:[″\"]|['′]{2})\\s{0,3})?(?:.|[\\r\\n]){0,100}?[EWew]\\.?\\s{0,3}(?:0(?:\\d\\d?)?|1(?:[0-7]\\d?|[89])?|[2-9]\\d?)°\\s{0,3}[0-5]\\d?\\s{0,3}['′](?:\\s{0,3}[0-5]\\d?(?:\\.\\d{1,4})?\\s{0,3}(?:[″\"]|['′]{2}))?|\\.\\d{1,6}\\s{0,3}['′](?:.|[\\r\\n]){0,100}?[EWew]\\.?(?:0(?:\\d\\d?)?|1(?:[0-7]\\d?|[89])?|[2-9]\\d?)°\\s{0,3}[0-5]\\d?\\.\\d{1,6}\\s{0,3}['′])|\\.\\d{3,6}°(?:.|[\\r\\n]){0,100}?[EWew]\\.?(?:0(?:\\d\\d?)?|1(?:[0-7]\\d?|[89])?|[2-9]\\d?)\\.\\d{3,6}°))",  # spellchecker:disable-line
            },
        ]

    @classmethod
    def generate_performance_text(cls, size_mb: int) -> str:
        """Generate large text for performance testing using the performance base text."""
        base_text = cls.PERFORMANCE_BASE_TEXT
        base_size = len(base_text.encode("utf-8"))
        target_size = size_mb * 1024 * 1024  # Convert MB to bytes

        # Calculate how many repetitions we need
        repetitions = (target_size // base_size) + 1

        # Create large text by repeating base text with variations
        large_text = ""
        for i in range(repetitions):
            # Add some variation to prevent exact duplicates
            variation_marker = f"\n\n--- Performance Test Block {i + 1} ---\n\n"
            large_text += variation_marker + base_text

        # Trim to approximately the target size
        return large_text[:target_size]
