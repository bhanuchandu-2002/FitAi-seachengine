import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger(__name__)


def is_email_configured() -> bool:
    return bool(settings.SMTP_HOST.strip() and settings.EMAIL_FROM.strip())


def _send_email(to_email: str, subject: str, body: str) -> None:
    if not is_email_configured():
        logger.info("Email not configured; skipping send to %s", to_email)
        return

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.EMAIL_FROM
    message["To"] = to_email
    message.set_content(body)

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
        if settings.SMTP_USE_TLS:
            server.starttls()
        if settings.SMTP_USER:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(message)


def send_password_reset_email(to_email: str, token: str) -> None:
    reset_url = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={token}"
    body = (
        "You requested a password reset for your FitAI account.\n\n"
        f"Reset your password using this link (valid for 1 hour):\n{reset_url}\n\n"
        "If you did not request this, you can safely ignore this email."
    )
    _send_email(to_email, "Reset your FitAI password", body)


def send_verification_email(to_email: str, token: str) -> None:
    verify_url = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={token}"
    body = (
        "Welcome to FitAI!\n\n"
        f"Verify your email address using this link:\n{verify_url}\n\n"
        "If you did not create an account, you can safely ignore this email."
    )
    _send_email(to_email, "Verify your FitAI email", body)


def send_price_alert_confirmation_email(
    to_email: str,
    *,
    product_title: str,
    store: str,
    target_price: float,
    currency: str,
) -> None:
    body = (
        "Your FitAI price drop alert is active.\n\n"
        f"Product: {product_title}\n"
        f"Store: {store}\n"
        f"Alert price: {currency} {target_price:.0f}\n\n"
        "We'll email you when the price drops to or below your target."
    )
    _send_email(to_email, f"Price alert set — {product_title}", body)
