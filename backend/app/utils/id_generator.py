from __future__ import annotations
"""Utility functions for ID generation and time."""

import ulid
from datetime import datetime, timezone


def generate_id(prefix: str = "") -> str:
    """Generate a ULID-based unique identifier with optional prefix."""
    uid = str(ulid.new())
    return f"{prefix}{uid}" if prefix else uid


def generate_order_id() -> str:
    return generate_id("ORD-")


def generate_session_id() -> str:
    return generate_id("SES-")


def utc_now() -> str:
    """Return current UTC timestamp as ISO string."""
    return datetime.now(timezone.utc).isoformat()


def utc_now_dt() -> datetime:
    return datetime.now(timezone.utc)
