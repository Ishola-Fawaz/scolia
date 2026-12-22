"""Outgoing email. Only the console backend exists so far: it writes each email to the log."""

import logging

from app.core.config import get_settings

logger = logging.getLogger("scolia")


def send_email(to: str, subject: str, body: str) -> None:
    settings = get_settings()
    if settings.environment in ("staging", "production"):
        # Never log addresses or links outside development.
        logger.warning("email not sent: no email provider is configured")
        return
    logger.info("email", extra={"context": {"to": to, "subject": subject, "body": body}})
