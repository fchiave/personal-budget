# src/ledger/models.py
from dataclasses import dataclass
from datetime import date
from typing import Literal

# Status values - keep in sync with the CHECK constraint in schema.sql
Status = Literal["pending", "categorized", "needs_review", "verified"]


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
    status: Status = "pending"

    # ---------- helper methods ----------
    def to_sql_params(self) -> tuple:
        """
        Return a tuple of values in the exact order expected by
        the INSERT statement.  Do **not** include the auto-generated `id`.
        """
        return (
            self.transaction_date,
            self.posted_date,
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
        ) = row

        return LedgerEntry(
            id=_id,
            transaction_date=transaction_date,
            posted_date=posted_date,
            card_no=card_no,
            raw_description=raw_description,
            bank_category=bank_category,
            fingerprint=fingerprint,
            amount_cents=amount_cents,
            clean_merchant=clean_merchant,
            clean_category=clean_category,
            status=status,
        )
