"""Outgoing email.

"console" writes each email to the log, for development and tests. "smtp" sends it
through any provider's SMTP server. Settings refuse to start staging or production
without SMTP, so links are never logged there.
"""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr

from app.core.config import Settings, get_settings

logger = logging.getLogger("scolia")


def build_message(settings: Settings, to: str, subject: str, body: str) -> EmailMessage:
    message = EmailMessage()
    message["From"] = settings.email_from
    message["To"] = to
    message["Subject"] = subject
    message["Date"] = formatdate(localtime=False)
    domain = parseaddr(settings.email_from)[1].rpartition("@")[2] or None
    message["Message-ID"] = make_msgid(domain=domain)
    message["Auto-Submitted"] = "auto-generated"
    message.set_content(body)
    return message


def _send_smtp(settings: Settings, message: EmailMessage) -> None:
    context = ssl.create_default_context()
    timeout = settings.smtp_timeout_seconds
    if settings.smtp_security == "ssl":
        client = smtplib.SMTP_SSL(
            settings.smtp_host, settings.smtp_port, timeout=timeout, context=context
        )
    else:
        client = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=timeout)
    with client:
        if settings.smtp_security == "starttls":
            client.starttls(context=context)
        if settings.smtp_username:
            client.login(settings.smtp_username, settings.smtp_password.get_secret_value())
        client.send_message(message)


def send_email(to: str, subject: str, body: str) -> bool:
    """Send one email. Runs after the response, so failures are logged, never raised."""
    settings = get_settings()
    if settings.email_backend == "console":
        if settings.environment in ("staging", "production"):  # settings prevent this
            logger.error("email not sent: console email is for development only")
            return False
        logger.info("email", extra={"context": {"to": to, "subject": subject, "body": body}})
        return True
    try:
        _send_smtp(settings, build_message(settings, to, subject, body))
    except (smtplib.SMTPException, OSError) as exc:
        # The address and content stay out of the log.
        logger.error(
            "email failed",
            extra={"context": {"error": type(exc).__name__, "subject": subject}},
        )
        return False
    logger.info("email sent", extra={"context": {"subject": subject}})
    return True
