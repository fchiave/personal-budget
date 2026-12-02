import hashlib
from datetime import date


def fingerprint(
    raw_description: str,
    transaction_date: date,
    amount_cents: int,
    occurrence: int = 0,
) -> str:
    """Return a SHA-256 hex digest used as the unique fingerprint."""
    data = f"{raw_description}|{transaction_date.isoformat()}|{amount_cents}|{occurrence}"
    return hashlib.sha256(data.encode("utf-8")).hexdigest()
