"""Structured logging configuration — PII-safe, JSON-formatted.

CRITICAL RULES:
- NEVER log email bodies, subjects, or recipient details
- NEVER log OAuth tokens, API keys, or passwords
- Use thread_id / message_id references only
- All log output is structured JSON for machine parsing
"""

import logging
import sys

import structlog


def _filter_pii(
    logger: structlog.types.WrappedLogger,
    method_name: str,
    event_dict: structlog.types.EventDict,
) -> structlog.types.EventDict:
    """Remove any accidentally included PII fields from log events.

    This is a safety net — code should not log PII in the first place,
    but this filter catches accidental leakage.
    """
    sensitive_keys = {
        "body",
        "email_body",
        "body_text",
        "body_html",
        "subject",
        "email_subject",
        "recipients",
        "to",
        "cc",
        "bcc",
        "token",
        "access_token",
        "refresh_token",
        "api_key",
        "password",
        "secret",
        "encryption_key",
        "credential",
    }
    for key in list(event_dict.keys()):
        if key.lower() in sensitive_keys:
            event_dict[key] = "[REDACTED]"
    return event_dict


def setup_logging(log_level: str = "INFO") -> None:
    """Configure structured logging for the application.

    Args:
        log_level: Minimum log level (DEBUG, INFO, WARNING, ERROR).
    """
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.UnicodeDecoder(),
            _filter_pii,
            structlog.processors.format_exc_info,
            structlog.dev.ConsoleRenderer()
            if sys.stderr.isatty()
            else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure standard library logging to route through structlog
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stderr,
        level=getattr(logging, log_level.upper(), logging.INFO),
    )

    # Silence noisy third-party loggers
    for noisy_logger in [
        "googleapiclient.discovery",
        "google.auth.transport.requests",
        "urllib3.connectionpool",
        "httpcore",
        "httpx",
        "asyncio",
    ]:
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance.

    Args:
        name: Logger name (typically __name__ of the calling module).

    Returns:
        A configured structlog BoundLogger.
    """
    return structlog.get_logger(name)
