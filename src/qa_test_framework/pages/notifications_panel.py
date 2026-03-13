"""Notifications panel interactions."""

import allure
from playwright.sync_api import Locator, Page, expect


class NotificationsPanel:
    """Helper for interacting with the in-app notifications panel."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.notifications_button_selector = 'button[data-testid="notificationsBtn"]'
        self.notification_item_selector = "li.MuiListItem-root"
        self.view_invites_button_selector = 'button[aria-label="View Invites"]'

    @allure.step("Open notifications panel")
    def open_panel(self) -> NotificationsPanel:
        """Open the notifications panel."""
        notifications_button = self.page.locator(self.notifications_button_selector)
        expect(notifications_button).to_be_visible(timeout=20000)
        notifications_button.click()
        self.page.wait_for_timeout(300)
        return self

    def _find_workspace_invite_item(self, workspace_name: str, timeout: int) -> Locator:
        notification_item = (
            self.page.locator(self.notification_item_selector)
            .filter(has_text="Workspace Invite")
            .filter(has_text=workspace_name)
            .first
        )
        expect(notification_item).to_be_visible(timeout=timeout)
        invite_text = notification_item.inner_text()
        allure.attach(
            invite_text,
            name="Workspace Invite Notification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return notification_item

    def _find_workspace_created_item(self, workspace_name: str, timeout: int) -> Locator:
        notification_item = (
            self.page.locator(self.notification_item_selector).filter(has_text="created.").filter(has_text=workspace_name).first
        )
        expect(notification_item).to_be_visible(timeout=timeout)
        notification_text = notification_item.inner_text()
        allure.attach(
            notification_text,
            name="Workspace Created Notification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return notification_item

    @allure.step("Verify workspace invite notification for {workspace_name}")
    def verify_workspace_invite(self, workspace_name: str, timeout: int = 30000) -> NotificationsPanel:
        """Ensure the workspace invite notification is visible."""
        self._find_workspace_invite_item(workspace_name, timeout)
        return self

    @allure.step("Verify workspace created notification for {workspace_name}")
    def verify_workspace_created_notification(self, workspace_name: str, timeout: int = 30000) -> NotificationsPanel:
        """Ensure the 'Workspace \"<name>\" created.' notification is visible."""
        self._find_workspace_created_item(workspace_name, timeout)
        return self

    @allure.step("Open workspace invites page from notification: {workspace_name}")
    def open_invite_from_notification(self, workspace_name: str, timeout: int = 30000) -> NotificationsPanel:
        """Click the View Invites button for the desired workspace notification."""
        notification_item = self._find_workspace_created_item(workspace_name, timeout)
        view_invites_button = notification_item.locator(self.view_invites_button_selector).first
        expect(view_invites_button).to_be_visible(timeout=timeout)
        view_invites_button.click()
        return self

    def _find_job_review_notification(self, job_name: str, timeout: int) -> Locator:
        notification_item = (
            self.page.locator(self.notification_item_selector)
            .filter(has_text="Job Review Requested")
            .filter(has_text=job_name)
            .first
        )
        expect(notification_item).to_be_visible(timeout=timeout)
        notification_text = notification_item.inner_text()
        allure.attach(
            notification_text,
            name="Job Review Notification",
            attachment_type=allure.attachment_type.TEXT,
        )
        return notification_item

    @allure.step("Verify job review notification for {job_name}")
    def verify_job_review_notification(self, job_name: str, timeout: int = 30000) -> NotificationsPanel:
        """Ensure a job review notification referencing the job name is visible."""
        self._find_job_review_notification(job_name, timeout)
        return self

    @allure.step("Open job review from notification: {job_name}")
    def open_job_review_from_notification(self, job_name: str, timeout: int = 30000) -> NotificationsPanel:
        """Navigate to the job details page by clicking the job review notification."""
        notification_item = self._find_job_review_notification(job_name, timeout)
        notification_item.click()
        return self
