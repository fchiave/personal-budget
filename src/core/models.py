from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

# Expected CSV header names — column order does not matter
REQUIRED_COLUMNS: frozenset[str] = frozenset(
    {
        "Transaction Date",
        "Posted Date",
        "Card No.",
        "Description",
        "Category",
        "Debit",
        "Credit",
    }
)


@dataclass(frozen=True, slots=True)
class Transaction:
    """Normalized, immutable financial transaction record."""

    transaction_date: date
    posted_date: date
    card_no: str
    description: str
    category: str
    amount: Decimal


# Status values - set of valid states for a ledger entry
class Status(StrEnum):
    PENDING = "pending"
    CATEGORIZED = "categorized"
    NEEDS_REVIEW = "needs_review"
    VERIFIED = "verified"


@dataclass(frozen=True, slots=True, kw_only=True)
class LedgerEntry:
    id: int | None = None

    # Core financial data
    transaction_date: date
    posted_date: date
    card_no: str
    raw_description: str
    bank_category: str | None = None

    # Dedupe key - SHA-256 hash of (raw_description, transaction_date, amount_cents, occurrence)
    fingerprint: str

    # Amount stored in *cents* to avoid float rounding issues
    amount_cents: int

    # Optional LLM enrichment columns
    clean_merchant: str | None = None
    clean_category: str | None = None

    # Status of the enrichment pipeline
    status: Status = Status.PENDING

    # ---------- helper methods ----------
    def to_sql_params(self) -> tuple:
        """
        Return a tuple of values in the exact order expected by
        the INSERT statement.  Do **not** include the auto-generated `id`.
        """
        return (
            self.transaction_date.isoformat(),
            self.posted_date.isoformat(),
            self.card_no,
            self.raw_description,
            self.bank_category,
            self.fingerprint,
            self.amount_cents,
            self.clean_merchant,
            self.clean_category,
            self.status,
        )

    @staticmethod
    def from_sql_row(row: tuple) -> "LedgerEntry":
        """
        Create a LedgerEntry from a SQLite row tuple.
        The row order must match the table definition.
        """
        (
            _id,
            transaction_date,
            posted_date,
            card_no,
            raw_description,
            bank_category,
            fingerprint,
            amount_cents,
            clean_merchant,
            clean_category,
            status,
            *_,
        ) = row

        return LedgerEntry(
            id=_id,
            transaction_date=date.fromisoformat(transaction_date),
            posted_date=date.fromisoformat(posted_date),
            card_no=card_no,
            raw_description=raw_description,
            bank_category=bank_category,
            fingerprint=fingerprint,
            amount_cents=amount_cents,
            clean_merchant=clean_merchant,
            clean_category=clean_category,
            status=status,
        )
