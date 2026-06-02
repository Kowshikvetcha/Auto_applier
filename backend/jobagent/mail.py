"""
Email service to send notifications and digests via SMTP.
"""

import asyncio
import smtplib
from email.message import EmailMessage
from urllib.parse import urlparse
import structlog
from sqlmodel.ext.asyncio.session import AsyncSession

from jobagent.config import get_settings
from jobagent.store.repo import UserRepo, SettingsRepo, ApplicationRepo

log = structlog.get_logger()


def send_raw_email(to_email: str, subject: str, text_content: str, html_content: str = ""):
    """Send an email using standard smtplib."""
    settings = get_settings()
    if not settings.smtp_url:
        log.info("mail.send_mock", to=to_email, subject=subject, text=text_content)
        return

    try:
        parsed = urlparse(settings.smtp_url)
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.smtp_from
        msg["To"] = to_email
        msg.set_content(text_content)
        if html_content:
            msg.add_alternative(html_content, subtype="html")

        host = parsed.hostname or "localhost"
        port = parsed.port
        use_ssl = parsed.scheme == "smtps"
        if port is None:
            port = 465 if use_ssl else 587

        if use_ssl:
            with smtplib.SMTP_SSL(host, port, timeout=10) as server:
                if parsed.username and parsed.password:
                    server.login(parsed.username, parsed.password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=10) as server:
                server.ehlo()
                try:
                    server.starttls()
                    server.ehlo()
                except Exception:
                    pass  # starttls not supported
                if parsed.username and parsed.password:
                    server.login(parsed.username, parsed.password)
                server.send_message(msg)
        log.info("mail.sent", to=to_email, subject=subject)
    except Exception as e:
        log.error("mail.send_error", to=to_email, subject=subject, error=str(e))


async def send_email_async(to_email: str, subject: str, text_content: str, html_content: str = ""):
    """Send email asynchronously by running in a thread pool."""
    await asyncio.to_thread(send_raw_email, to_email, subject, text_content, html_content)


async def notify_review_needed(user_id: str, count: int, session: AsyncSession):
    """Notify user that new applications require manual review."""
    user_repo = UserRepo(session)
    settings_repo = SettingsRepo(session)

    user = await user_repo.get_by_id(user_id)
    if not user:
        return

    settings = await settings_repo.get_or_create(user_id)
    notif_settings = settings.notifications or {}
    if not notif_settings.get("email_review_needed", True):
        return

    app_url = get_settings().app_url.rstrip("/")
    subject = f"AutoApply Job Agent: {count} applications need your review"
    text = (
        f"Hello,\n\n"
        f"Your job agent run has completed and found {count} applications that require your review before submission.\n\n"
        f"Log in to your dashboard to review and approve them:\n{app_url}/applications?status=NEEDS_REVIEW\n\n"
        f"Best,\nAutoApply Team"
    )
    html = (
        f"<p>Hello,</p>"
        f"<p>Your job agent run has completed and found <strong>{count}</strong> applications that require your review before submission.</p>"
        f"<p>Log in to your <a href=\"{app_url}/applications?status=NEEDS_REVIEW\">dashboard</a> to review and approve them.</p>"
        f"<br>"
        f"<p>Best,<br>AutoApply Team</p>"
    )

    await send_email_async(user.email, subject, text, html)


async def notify_run_failed(user_id: str, error_message: str, session: AsyncSession):
    """Notify user that a pipeline run failed."""
    user_repo = UserRepo(session)
    settings_repo = SettingsRepo(session)

    user = await user_repo.get_by_id(user_id)
    if not user:
        return

    settings = await settings_repo.get_or_create(user_id)
    notif_settings = settings.notifications or {}
    if not notif_settings.get("email_run_failed", True):
        return

    subject = "AutoApply Job Agent: Run Failed"
    text = (
        f"Hello,\n\n"
        f"A background job run for your account failed with the following error:\n\n"
        f"{error_message}\n\n"
        f"Please check your settings and resume.\n\n"
        f"Best,\nAutoApply Team"
    )
    html = (
        f"<p>Hello,</p>"
        f"<p>A background job run for your account failed with the following error:</p>"
        f"<p><code>{error_message}</code></p>"
        f"<p>Please check your settings and resume.</p>"
        f"<br>"
        f"<p>Best,<br>AutoApply Team</p>"
    )

    await send_email_async(user.email, subject, text, html)


async def notify_weekly_digest(user_id: str, session: AsyncSession):
    """Notify user with a weekly digest of submitted applications."""
    user_repo = UserRepo(session)
    settings_repo = SettingsRepo(session)
    app_repo = ApplicationRepo(session)

    user = await user_repo.get_by_id(user_id)
    if not user:
        return

    settings = await settings_repo.get_or_create(user_id)
    notif_settings = settings.notifications or {}
    if not notif_settings.get("email_weekly_digest", True):
        return

    count = await app_repo.count_submitted_this_week(user_id)

    subject = "AutoApply Job Agent: Weekly Digest"
    text = (
        f"Hello,\n\n"
        f"Here is your weekly summary:\n\n"
        f"We successfully submitted {count} applications on your behalf this week.\n\n"
        f"Best,\nAutoApply Team"
    )
    html = (
        f"<p>Hello,</p>"
        f"<p>Here is your weekly summary:</p>"
        f"<p>We successfully submitted <strong>{count}</strong> applications on your behalf this week.</p>"
        f"<br>"
        f"<p>Best,<br>AutoApply Team</p>"
    )

    await send_email_async(user.email, subject, text, html)
