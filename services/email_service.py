import smtplib
import logging
from email.message import EmailMessage
from core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    @staticmethod
    def send_email(to_email: str, subject: str, body: str) -> bool:
        if not settings.SMTP_HOST or not settings.SMTP_FROM_EMAIL:
            logger.warning("SMTP is not configured. Skipping email to %s", to_email)
            return False

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM_EMAIL
        msg["To"] = to_email
        msg.set_content(body)

        try:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20) as server:
                if settings.SMTP_USE_TLS:
                    server.starttls()
                if settings.SMTP_USERNAME:
                    server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(msg)
            return True
        except smtplib.SMTPException as exc:
            logger.exception("SMTP error while sending email to %s: %s", to_email, exc)
            return False
        except Exception as exc:
            logger.exception("Unexpected error while sending email to %s: %s", to_email, exc)
            return False
