"""
Time helpers.

Our Postgres columns are TIMESTAMP WITH TIME ZONE, and asyncpg rejects naive
datetimes ("Datetime values must have timezone information"). Always build
timestamps with utcnow() so every write is timezone-aware.
"""
from datetime import datetime, timezone


def utcnow() -> datetime:
    """Current UTC time as a timezone-aware datetime."""
    return datetime.now(timezone.utc)
