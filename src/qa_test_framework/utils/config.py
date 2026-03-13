"""Configuration module for reading environment variables and centralizing config."""

import os

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Centralized configuration class."""

    # Environment-specific URL components
    SANDBOX: str = os.getenv("SANDBOX", "release-candidate")
    ORGANIZATION: str = os.getenv("ORGANIZATION", "opaque-dev")
    TENANT: str = os.getenv("TENANT", "stage1")
    VERSION: str = os.getenv("VERSION", "v2.5")
    CLIENT_IN_PATH: str = os.getenv("CLIENT_IN_PATH", "FALSE")
    DOMAIN_SEGMENT: str = os.getenv("DOMAIN_SEGMENT", "opaque-int")
    BASE_URL_OVERRIDE: str | None = os.getenv("OPAQUE_BASE_URL")
    REST_URL_OVERRIDE: str | None = os.getenv("OPAQUE_REST_URL")

    def __init__(self) -> None:
        """Initialize the Config class and set required environment variables for SDK compatibility."""
        # Normalize optional overrides for downstream consumers
        if os.getenv("OPAQUE_BASE_URL"):
            os.environ["OPAQUE_BASE_URL"] = os.environ["OPAQUE_BASE_URL"].rstrip("/")

        # Set OPAQUE_REST_URL environment variable for SDK compatibility
        if os.getenv("OPAQUE_REST_URL"):
            os.environ["OPAQUE_REST_URL"] = os.environ["OPAQUE_REST_URL"].rstrip("/")
        else:
            opaque_rest_url = self.get_opaque_rest_url()
            os.environ["OPAQUE_REST_URL"] = opaque_rest_url
            print(f"[CONFIG] Set OPAQUE_REST_URL environment variable: {opaque_rest_url}")
        if not os.getenv("OPAQUE_DATAPLANE_DOMAIN") and self.TENANT == "dev-westus":
            dataplane_domain = self.get_dev_dataplane_domain()
            os.environ["OPAQUE_DATAPLANE_DOMAIN"] = dataplane_domain
            print(f"[CONFIG] Set OPAQUE_DATAPLANE_DOMAIN environment variable: {dataplane_domain}")

    # Authentication
    USERNAME: str = os.environ["USERNAME"]
    PASSWORD: str = os.environ["PASSWORD"]
    PASSKEY: str = os.environ["PASSKEY"]
    USERNAME_SECONDARY: str | None = os.getenv("USERNAME_2")
    PASSWORD_SECONDARY: str | None = os.getenv("PASSWORD_2")
    PASSKEY_SECONDARY: str | None = os.getenv("PASSKEY_2")
    USERNAME_TERTIARY: str | None = os.getenv("USERNAME_3")
    PASSWORD_TERTIARY: str | None = os.getenv("PASSWORD_3")
    PASSKEY_TERTIARY: str | None = os.getenv("PASSKEY_3")

    # Browser Configuration
    HEADLESS: bool = os.getenv("HEADLESS", "false").lower() == "true"
    BROWSER: str = os.getenv("BROWSER", "chromium")
    TIMEOUT: int = int(os.getenv("TIMEOUT", "30000"))

    # Okta Configuration
    OKTA_API_URL: str = os.getenv("OKTA_API_URL", "")
    OKTA_API_TOKEN: str = os.getenv("OKTA_API_TOKEN", "")
    OKTA_APP_ID: str = os.getenv("OKTA_APP_ID", "")

    # Auth0 Configuration
    AUTH0_API_URL: str = os.getenv("AUTH0_API_URL", "")
    AUTH0_CLIENT_ID: str = os.getenv("AUTH0_CLIENT_ID", "")
    AUTH0_CLIENT_SECRET: str = os.getenv("AUTH0_CLIENT_SECRET", "")
    AUTH0_ORG_ID: str = os.getenv("AUTH0_ORG_ID", "")
    AUTH0_SECONDARY_ORG_ID: str = os.getenv("AUTH0_SECONDARY_ORG_ID", "")

    # API Keys for Integrations
    AZUREAI_API_KEY: str = os.getenv("AZUREAI_API_KEY", "")
    AZUREAI_API_KEY_DEMO: str = os.getenv("AZUREAI_API_KEY_DEMO", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    # Dynamic URL properties
    @classmethod
    def get_base_url(cls) -> str:
        """Get the base application URL dynamically constructed from environment variables."""
        base_override = os.getenv("OPAQUE_BASE_URL") or cls.BASE_URL_OVERRIDE
        if base_override:
            return base_override.rstrip("/")
        client_segment = ".client" if cls.CLIENT_IN_PATH.upper() != "FALSE" else ""
        return f"https://app.{cls.SANDBOX}.{cls.TENANT}{client_segment}.{cls.DOMAIN_SEGMENT}.com"

    @classmethod
    def get_opaque_rest_url(cls) -> str:
        """Get the REST API URL dynamically constructed from environment variables."""
        rest_override = os.getenv("OPAQUE_REST_URL") or cls.REST_URL_OVERRIDE
        if rest_override:
            return rest_override.rstrip("/")
        client_segment = ".client" if cls.CLIENT_IN_PATH.upper() != "FALSE" else ""
        return f"https://api.{cls.SANDBOX}.{cls.TENANT}{client_segment}.{cls.DOMAIN_SEGMENT}.com/{cls.VERSION}"

    @classmethod
    def get_email_domain(cls) -> str:
        """Get the appropriate email domain based on the tenant configuration."""
        if cls.TENANT == "dev-westus":
            return "@pw-opaque.co"
        if cls.TENANT in ["stage1", "prod"]:
            return "@opq-stage.co"
        # Raise error for unconfigured tenants
        msg = (
            f"Tenant '{cls.TENANT}' is not configured for email domain mapping. Supported tenants: 'dev-westus', 'stage1', 'prod'"
        )
        raise ValueError(msg)

    # Validation
    @classmethod
    def validate_required_configs(cls) -> None:
        """Validate that required configuration values are present."""
        required_configs = [
            ("USERNAME", cls.USERNAME),
            ("PASSWORD", cls.PASSWORD),
            ("PASSKEY", cls.PASSKEY),
        ]

        missing_configs = [name for name, value in required_configs if not value or "your_" in value]

        if missing_configs:
            msg = f"Missing or placeholder configuration: {', '.join(missing_configs)}"
            raise ValueError(msg)

    @classmethod
    def get_login_url(cls) -> str:
        """Get the login URL."""
        base_url = cls.get_base_url().rstrip("/")
        return f"{base_url}/#/login"

    @classmethod
    def get_dev_dataplane_domain(cls) -> str:
        """Construct dataplane domain for dev-westus if not provided."""
        return f"{cls.SANDBOX}-opaque-dev.{cls.TENANT}.dataplane.{cls.DOMAIN_SEGMENT}.com"
