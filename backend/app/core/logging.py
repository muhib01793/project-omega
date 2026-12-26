"""Structured logging with automatic secret redaction."""

from __future__ import annotations

import logging
import re
from typing import Any

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(AIza[0-9A-Za-z\-_]{20,})"),
    re.compile(r"(sk-[0-9A-Za-z\-_]{16,})"),
    re.compile(r"(ghp_[0-9A-Za-z]{20,})"),
    re.compile(r"(Bearer\s+[0-9A-Za-z\-_\.=]+)", re.IGNORECASE),
    re.compile(r"((?:api_key|secret|password|token|authorization)\s*[:=]\s*['\"]?)([^'\"\s,}]+)", re.IGNORECASE),
)

_SENSITIVE_KEYS = {
    "password",
    "password_hash",
    "api_key",
    "secret",
    "secret_key",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
    "gemini_api_key",
    "openai_api_key",
}


def redact_text(value: str) -> str:
    """Redact common credentials and secrets from arbitrary strings."""
    result = value
    for idx, pattern in enumerate(_SECRET_PATTERNS):
        if idx == 4:
            result = pattern.sub(r"\1[REDACTED]", result)
        else:
            result = pattern.sub("[REDACTED]", result)
    return result


def redact_data(data: Any) -> Any:
    """Recursively redact sensitive keys and credential patterns in JSON-like data."""
    if isinstance(data, dict):
        sanitized: dict[str, Any] = {}
        for k, v in data.items():
            if str(k).lower() in _SENSITIVE_KEYS:
                sanitized[str(k)] = "[REDACTED]"
            else:
                sanitized[str(k)] = redact_data(v)
        return sanitized
    if isinstance(data, list):
        return [redact_data(item) for item in data]
    if isinstance(data, str):
        return redact_text(data)
    return data


class RedactingFilter(logging.Filter):
    """Logging filter that strips secrets from log messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
            record.msg = redact_text(rendered)
            record.args = ()
        except Exception:
            pass
        return True


def configure_logging(level: str = "INFO") -> None:
    """Configure root application logger with redaction."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        root.addHandler(handler)
    redactor = RedactingFilter()
    for handler in root.handlers:
        if not any(isinstance(f, RedactingFilter) for f in handler.filters):
            handler.addFilter(redactor)
