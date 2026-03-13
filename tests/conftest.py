"""Pytest configuration and shared fixtures."""

import json
import os
import shlex
from collections.abc import Generator
from typing import Any

import allure
import pytest
from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    sync_playwright,
)

from qa_test_framework.pages.login_page import LoginPage
from qa_test_framework.services.authentication_service import AuthenticationService
from qa_test_framework.services.redaction_workflow_service import (
    RedactionWorkflowService,
)
from qa_test_framework.services.token_service import TokenService
from qa_test_framework.services.workspace_api_service import WorkspaceApiService
from qa_test_framework.utils.config import Config


def _chromium_launch_args() -> list[str]:
    """Return Chromium launch args that suppress local network permission bubbles."""
    args = [
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-features=BlockInsecurePrivateNetworkRequests",
        "--enable-features=PrivateNetworkAccessSendPreflights",
        "--disable-features=LocalNetworkAccess",
        "--disable-features=LocalNetworkAccessViaLocalNetworkPermission",
    ]

    extra = os.getenv("CHROMIUM_EXTRA_ARGS", "").strip()
    if extra:
        args.extend(shlex.split(extra))

    return args


def _grant_local_network_permission(context: BrowserContext, origin: str) -> None:
    """Best-effort grant for Chromium local network access prompt."""
    permission_candidates = [
        "local-network",
        "local-network-access",
        "private-network",
    ]

    try:
        context.grant_permissions(permission_candidates, origin=origin)
        allure.attach(
            f"Granted context permissions {permission_candidates} for {origin}",
            name="Local Network Permission",
            attachment_type=allure.attachment_type.TEXT,
        )
    except Exception as e:
        allure.attach(
            f"Context grant_permissions failed for {origin}: {e!s}",
            name="Local Network Permission Warning",
            attachment_type=allure.attachment_type.TEXT,
        )

    # Try CDP grant as a fallback (Chromium only)
    try:
        page = context.new_page()
        try:
            cdp = context.new_cdp_session(page)
            try:
                cdp.send(
                    "Browser.grantPermissions",
                    {
                        "origin": origin,
                        "permissions": permission_candidates,
                    },
                )
                allure.attach(
                    f"Granted CDP permissions {permission_candidates} for {origin}",
                    name="Local Network Permission",
                    attachment_type=allure.attachment_type.TEXT,
                )
            except Exception as grant_error:
                allure.attach(
                    f"CDP Browser.grantPermissions failed for {origin}: {grant_error!s}",
                    name="Local Network Permission Warning",
                    attachment_type=allure.attachment_type.TEXT,
                )

            try:
                cdp.send(
                    "Browser.setPermissionSettings",
                    {
                        "origin": origin,
                        "permission": "local-network",
                        "setting": "granted",
                    },
                )
                allure.attach(
                    f"CDP setPermissionSettings granted for {origin}",
                    name="Local Network Permission",
                    attachment_type=allure.attachment_type.TEXT,
                )
            except Exception as set_error:
                allure.attach(
                    f"CDP setPermissionSettings failed for {origin}: {set_error!s}",
                    name="Local Network Permission Warning",
                    attachment_type=allure.attachment_type.TEXT,
                )
        finally:
            page.close()
    except Exception as e:
        allure.attach(
            f"CDP grantPermissions failed for {origin}: {e!s}",
            name="Local Network Permission Warning",
            attachment_type=allure.attachment_type.TEXT,
        )


@pytest.fixture(scope="session")
def config() -> Config:
    """Configuration fixture.

    Returns:
        Config instance
    """
    # Create Config instance to trigger environment variable setup
    config_instance = Config()
    Config.validate_required_configs()
    return config_instance


@pytest.fixture(scope="session")
def playwright_instance() -> Generator[Playwright]:
    """Playwright instance fixture.

    Yields:
        Playwright instance
    """
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance: Playwright, config: Config) -> Generator[Browser]:
    """Browser fixture.

    Args:
        playwright_instance: Playwright instance
        config: Configuration instance

    Yields:
        Browser instance
    """
    browser_type = getattr(playwright_instance, config.BROWSER)
    launch_kwargs: dict[str, Any] = {"headless": config.HEADLESS}
    if config.BROWSER == "chromium":
        launch_kwargs["args"] = _chromium_launch_args()
    browser = browser_type.launch(**launch_kwargs)
    yield browser
    browser.close()


@pytest.fixture(scope="session")
def authenticated_session(browser: Browser, config: Config) -> Generator[dict[str, Any]]:
    """Session-level authenticated browser context that persists across all tests.

    This fixture:
    - Performs login once per test session
    - Maintains browser context and page state
    - Can be reused across multiple test classes

    Args:
        browser: Browser instance
        config: Configuration instance

    Yields:
        Dictionary containing authenticated context, page, and home_url
    """
    with allure.step("Session-level authentication setup"):
        # Create a persistent context for the entire session
        context_kwargs: dict[str, Any] = {"accept_downloads": True}
        if config.BROWSER == "chromium":
            context_kwargs["permissions"] = ["local-network-access"]
        context = browser.new_context(**context_kwargs)
        page = context.new_page()
        if config.BROWSER == "chromium":
            _grant_local_network_permission(context, Config.get_base_url())

        # Perform authentication once
        auth_service = AuthenticationService(page, context, config)
        auth_service.login()

        # Store the home URL after successful login
        home_url = page.url

        allure.attach(
            f"User authenticated once for entire test session\nHome URL: {home_url}",
            name="Session Authentication",
            attachment_type=allure.attachment_type.TEXT,
        )

        yield {
            "context": context,
            "page": page,
            "home_url": home_url,
            "config": config,
        }

    # Cleanup after all tests
    with allure.step("Session-level cleanup"):
        page.close()
        context.close()
        allure.attach("Session authentication cleaned up", name="Session Cleanup", attachment_type=allure.attachment_type.TEXT)


@pytest.fixture
def authenticated_page(authenticated_session: dict[str, Any]) -> Generator[Page]:
    """Function-level fixture that provides an authenticated page and navigates back to home after each test.

    This fixture:
    - Reuses the session-level authenticated context
    - Automatically navigates back to home page after each test
    - Ensures clean state for each test

    Args:
        authenticated_session: Session-level authenticated session

    Yields:
        Authenticated Page instance
    """
    page = authenticated_session["page"]
    home_url = authenticated_session["home_url"]

    # Ensure we start at home page before the test
    with allure.step("Navigate to home page before test"):
        try:
            # Compare full URL so SPA route changes (hash fragments) don't get ignored.
            if page.url != home_url:
                page.goto(home_url)
                page.wait_for_load_state("domcontentloaded")
        except Exception as e:
            allure.attach(
                f"Failed to navigate to home: {e!s}",
                name="Pre-test Navigation Warning",
                attachment_type=allure.attachment_type.TEXT,
            )

    yield page

    # Navigate back to home page after the test
    with allure.step("Navigate back to home page after test"):
        try:
            # Compare full URL so SPA route changes (hash fragments) don't get ignored.
            if page.url != home_url:
                page.goto(home_url)
                page.wait_for_load_state("domcontentloaded")
                allure.attach(
                    f"Returned to home page: {home_url}",
                    name="Post-test Navigation",
                    attachment_type=allure.attachment_type.TEXT,
                )
        except Exception as e:
            allure.attach(
                f"Failed to return to home: {e!s}",
                name="Post-test Navigation Error",
                attachment_type=allure.attachment_type.TEXT,
            )


@pytest.fixture
def browser_context(browser: Browser, config: Config) -> Generator[BrowserContext]:
    """Browser context fixture.

    Args:
        browser: Browser instance

    Yields:
        Browser context
    """
    context_kwargs: dict[str, Any] = {"accept_downloads": True}
    if config.BROWSER == "chromium":
        context_kwargs["permissions"] = ["local-network-access"]
    context = browser.new_context(**context_kwargs)
    if config.BROWSER == "chromium":
        _grant_local_network_permission(context, Config.get_base_url())
    yield context
    context.close()


@pytest.fixture
def page(browser_context: BrowserContext) -> Generator[Page]:
    """Page fixture.

    Args:
        browser_context: Browser context

    Yields:
        Page instance
    """
    page = browser_context.new_page()
    yield page
    page.close()


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    """Login page fixture.

    Args:
        page: Page instance
        config: Configuration instance

    Returns:
        LoginPage instance
    """
    return LoginPage(page)


@pytest.fixture(scope="session")
def token_service() -> TokenService:
    """Token service fixture.

    Args:
        config: Configuration instance

    Returns:
        TokenService instance
    """
    return TokenService()


def _iter_playwright_pages(item: pytest.Item) -> list[tuple[str, Page]]:
    """Collect Playwright page instances associated with the current test item."""
    pages: list[tuple[str, Page]] = []
    seen_ids: set[int] = set()

    funcargs = getattr(item, "funcargs", {})

    def add_page(label: str, candidate: Page) -> None:
        page_id = id(candidate)
        if page_id in seen_ids:
            return
        seen_ids.add(page_id)
        pages.append((label, candidate))

    # Check all function arguments for Page instances
    for name, value in funcargs.items():
        # Only track actual Playwright Page objects to avoid attribute errors
        if isinstance(value, Page):
            add_page(name, value)

        # If it's a dictionary (like authenticated_session), check for page in it
        if isinstance(value, dict):
            page_value = value.get("page")
            if isinstance(page_value, Page):
                add_page(f"{name}['page']", page_value)

    return pages


@pytest.fixture(scope="session")
def workspace_api_service(authenticated_session: dict[str, Any]) -> WorkspaceApiService:
    """Session-level WorkspaceApiService that reuses authenticated session.

    Args:
        authenticated_session: Session-level authenticated session

    Returns:
        WorkspaceApiService instance
    """
    config = authenticated_session["config"]

    # Initialize the service but pass the tokens directly
    service = WorkspaceApiService(config)

    # Extract tokens from the authenticated session's context
    with allure.step("Extract API tokens from authenticated session"):
        try:
            # Get cookies from the context
            cookies = authenticated_session["context"].cookies()

            # Find the required tokens
            tokens = {}
            for cookie in cookies:
                if cookie["name"] == "refreshTokenCookie":
                    tokens["refreshTokenCookie"] = cookie["value"]
                elif cookie["name"] == "userIdentitySecret":
                    tokens["userIdentitySecret"] = cookie["value"]

            # Store tokens in the service for later API calls
            service.tokens = tokens

            allure.attach(
                json.dumps({"tokens_extracted": list(tokens.keys())}, indent=2),
                name="api_tokens_extracted",
                attachment_type=allure.attachment_type.JSON,
            )

            print(f"[INFO] Extracted API tokens from authenticated session: {list(tokens.keys())}")

        except Exception as e:
            print(f"[ERROR] Failed to extract tokens from authenticated session: {e}")
            raise

    return service


@pytest.fixture(scope="session")
def secondary_authenticated_session(browser: Browser, config: Config) -> Generator[dict[str, Any]]:
    """Session-level authenticated session for a secondary user."""
    if config.USERNAME_SECONDARY is None or config.PASSWORD_SECONDARY is None or config.PASSKEY_SECONDARY is None:
        pytest.skip("Secondary user credentials are not configured")

    with allure.step("Session-level authentication setup (secondary user)"):
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()

        auth_service = AuthenticationService(page, context, config)
        auth_service.login_existing_with_okta(
            config.USERNAME_SECONDARY,
            config.PASSWORD_SECONDARY,
            passkey=config.PASSKEY_SECONDARY,
        )

        home_url = page.url

        allure.attach(
            f"Secondary user authenticated\nHome URL: {home_url}",
            name="Secondary Session Authentication",
            attachment_type=allure.attachment_type.TEXT,
        )

        yield {
            "context": context,
            "page": page,
            "home_url": home_url,
            "config": config,
        }

    with allure.step("Secondary session-level cleanup"):
        page.close()
        context.close()
        allure.attach(
            "Secondary session cleaned up",
            name="Secondary Session Cleanup",
            attachment_type=allure.attachment_type.TEXT,
        )


@pytest.fixture
def secondary_authenticated_page(secondary_authenticated_session: dict[str, Any]) -> Generator[Page]:
    """Function-level fixture that provides an authenticated page for the secondary user."""
    page = secondary_authenticated_session["page"]
    home_url = secondary_authenticated_session["home_url"]

    with allure.step("Navigate secondary user to home page before test"):
        try:
            if page.url != home_url:
                page.goto(home_url)
                page.wait_for_load_state("domcontentloaded")
        except Exception as e:
            allure.attach(
                f"Secondary user failed to navigate to home: {e!s}",
                name="Secondary Pre-test Navigation Warning",
                attachment_type=allure.attachment_type.TEXT,
            )

    yield page

    with allure.step("Navigate secondary user back to home page after test"):
        try:
            if page.url != home_url:
                page.goto(home_url)
                page.wait_for_load_state("domcontentloaded")
                allure.attach(
                    f"Secondary user returned to home page: {home_url}",
                    name="Secondary Post-test Navigation",
                    attachment_type=allure.attachment_type.TEXT,
                )
        except Exception as e:
            allure.attach(
                f"Secondary user failed to return to home: {e!s}",
                name="Secondary Post-test Navigation Error",
                attachment_type=allure.attachment_type.TEXT,
            )


@pytest.fixture(scope="session")
def tertiary_authenticated_session(browser: Browser, config: Config) -> Generator[dict[str, Any]]:
    """Session-level authenticated session for a tertiary user."""
    if not (config.USERNAME_TERTIARY and config.PASSWORD_TERTIARY and config.PASSKEY_TERTIARY):
        pytest.skip("Tertiary user credentials are not configured. Set USERNAME_3, PASSWORD_3, and PASSKEY_3.")

    with allure.step("Session-level authentication setup (tertiary user)"):
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()

        auth_service = AuthenticationService(page, context, config)
        auth_service.login_existing_with_okta(
            config.USERNAME_TERTIARY,
            config.PASSWORD_TERTIARY,
            passkey=config.PASSKEY_TERTIARY,
        )

        home_url = page.url

        allure.attach(
            f"Tertiary user authenticated\nHome URL: {home_url}",
            name="Tertiary Session Authentication",
            attachment_type=allure.attachment_type.TEXT,
        )

        yield {
            "context": context,
            "page": page,
            "home_url": home_url,
            "config": config,
        }

    with allure.step("Tertiary session-level cleanup"):
        page.close()
        context.close()
        allure.attach(
            "Tertiary session cleaned up",
            name="Tertiary Session Cleanup",
            attachment_type=allure.attachment_type.TEXT,
        )


@pytest.fixture
def tertiary_authenticated_page(tertiary_authenticated_session: dict[str, Any]) -> Generator[Page]:
    """Function-level fixture that provides an authenticated page for the tertiary user."""
    page = tertiary_authenticated_session["page"]
    home_url = tertiary_authenticated_session["home_url"]

    with allure.step("Navigate tertiary user to home page before test"):
        try:
            if page.url != home_url:
                page.goto(home_url)
                page.wait_for_load_state("domcontentloaded")
        except Exception as e:
            allure.attach(
                f"Tertiary user failed to navigate to home: {e!s}",
                name="Tertiary Pre-test Navigation Warning",
                attachment_type=allure.attachment_type.TEXT,
            )

    yield page

    with allure.step("Navigate tertiary user back to home page after test"):
        try:
            if page.url != home_url:
                page.goto(home_url)
                page.wait_for_load_state("domcontentloaded")
                allure.attach(
                    f"Tertiary user returned to home page: {home_url}",
                    name="Tertiary Post-test Navigation",
                    attachment_type=allure.attachment_type.TEXT,
                )
        except Exception as e:
            allure.attach(
                f"Tertiary user failed to return to home: {e!s}",
                name="Tertiary Post-test Navigation Error",
                attachment_type=allure.attachment_type.TEXT,
            )


@pytest.fixture(scope="session")
def agentic_auth_tokens(playwright_instance: Playwright, config: Config) -> Generator[dict[str, str]]:
    """Provide API tokens for agentic workflow tests without relying on security helpers."""
    browser = playwright_instance.chromium.launch(
        headless=config.HEADLESS,
        args=_chromium_launch_args(),
    )
    context_kwargs: dict[str, Any] = {"accept_downloads": True}
    if config.BROWSER == "chromium":
        context_kwargs["permissions"] = ["local-network-access"]
    context = browser.new_context(**context_kwargs)
    _grant_local_network_permission(context, Config.get_base_url())
    page = context.new_page()

    try:
        auth_service = AuthenticationService(page, context, config)
        tokens = auth_service.login_and_extract_opaque_tokens()

        allure.attach(
            f"Retrieved opaque API tokens for agentic workflows: {list(tokens.keys())}",
            name="agentic_tokens_setup",
            attachment_type=allure.attachment_type.TEXT,
        )

        yield tokens
    finally:
        page.close()
        context.close()
        browser.close()


@pytest.fixture(scope="class")
def redaction_class_setup(agentic_auth_tokens: dict[str, str]) -> Generator[dict[str, Any]]:
    """
    Class-scoped fixture for redaction service tests that provisions a shared workspace.

    Returns:
        Dict containing initialized service and workspace metadata.
    """
    redaction_service = None
    workspace_data: dict[str, Any] | None = None
    workspace_uuid: str | None = None

    try:
        redaction_service = RedactionWorkflowService(agentic_auth_tokens)

        with allure.step("Create shared workspace for redaction tests"):
            workspace_data = redaction_service.create_workspace()
            workspace_uuid = workspace_data["uuid"]

            allure.attach(
                json.dumps(workspace_data, indent=2),
                name="redaction_workspace_setup",
                attachment_type=allure.attachment_type.JSON,
            )

        yield {
            "redaction_service": redaction_service,
            "workspace_uuid": workspace_uuid,
            "workspace_data": workspace_data,
        }

    finally:
        if redaction_service and workspace_uuid:
            try:
                with allure.step("Archive shared redaction workspace"):
                    redaction_service.archive_workspace(workspace_uuid)

                    allure.attach(
                        f"Archived redaction workspace: {workspace_uuid}",
                        name="redaction_workspace_cleanup",
                        attachment_type=allure.attachment_type.TEXT,
                    )
            except Exception as exc:
                allure.attach(
                    f"Failed to archive redaction workspace {workspace_uuid}: {exc!s}",
                    name="redaction_workspace_cleanup_warning",
                    attachment_type=allure.attachment_type.TEXT,
                )


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item: Any, call: Any) -> Any:  # noqa: ARG001
    """
    Hook to capture screenshots on test failure.

    This hook will automatically capture screenshots from ALL Playwright Page instances
    found in the test's fixtures, including:
    - page
    - authenticated_page
    - secondary_authenticated_page
    - tertiary_authenticated_page
    - page_with_response_capture
    - or any Page instance nested in dictionaries like authenticated_session['page']
    """
    outcome = yield
    rep = outcome.get_result()

    # Only capture on test failures during the call phase
    if rep.when == "call" and rep.failed:
        # Collect all Playwright page instances from the test's fixtures
        pages = _iter_playwright_pages(item)

        if pages:
            screenshots_captured = 0
            # Capture screenshots from ALL found pages (not just the first one)
            for fixture_name, page in pages:
                try:
                    # Check if the page is still alive and accessible
                    if page and not page.is_closed():
                        screenshot = page.screenshot(full_page=True)
                        allure.attach(
                            screenshot,
                            name=f"Screenshot on Failure ({fixture_name})",
                            attachment_type=allure.attachment_type.PNG,
                        )

                        # Also capture the current URL for context
                        try:
                            current_url = page.url
                            allure.attach(
                                current_url,
                                name=f"URL at Failure ({fixture_name})",
                                attachment_type=allure.attachment_type.TEXT,
                            )
                        except Exception:
                            pass

                        screenshots_captured += 1

                except Exception as e:
                    # Log the error but don't fail the test because of screenshot capture
                    allure.attach(
                        f"Failed to capture screenshot from {fixture_name}: {e!s}",
                        name=f"Screenshot Capture Error ({fixture_name})",
                        attachment_type=allure.attachment_type.TEXT,
                    )

            # Log summary of captured screenshots
            if screenshots_captured > 0:
                allure.attach(
                    f"Captured {screenshots_captured} screenshot(s) from active page(s)",
                    name="Screenshot Capture Summary",
                    attachment_type=allure.attachment_type.TEXT,
                )
