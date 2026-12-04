from datetime import date
from decimal import Decimal

from src.core import REQUIRED_COLUMNS, LedgerEntry, Transaction, fingerprint


def parse_amount(debit_raw: str | None, credit_raw: str | None) -> Decimal:
    """Convert raw Debit and Credit strings into a single signed Decimal amount.

    Debits are represented as negative values and credits as positive values.
    Raises ValueError if both fields are empty or whitespace-only.
    """
    debit_str = (debit_raw or "").strip()
    credit_str = (credit_raw or "").strip()

    if not debit_str and not credit_str:
        raise ValueError("Both Debit and Credit are empty")

    debit = Decimal(debit_str or "0")
    credit = Decimal(credit_str or "0")
    return credit - debit


def validate_csv_row(row: dict[str, str]) -> None:
    """Ensure all required columns exist in the row."""
    missing = REQUIRED_COLUMNS - row.keys()
    if missing and not (missing == {"Credit"} and row.get("Debit")):
        raise ValueError(f"Row missing columns: {sorted(missing)}")


# CSV Row -> Transaction Helpers
def row_to_transaction(row: dict[str, str]) -> Transaction:
    """Converts a CSV row (dict) into a Transaction instance"""
    validate_csv_row(row)

    return Transaction(
        transaction_date=date.fromisoformat(row["Transaction Date"].strip()),
        posted_date=date.fromisoformat(row["Posted Date"].strip()),
        card_no=row["Card No."].strip(),
        description=row["Description"].strip(),
        category=row["Category"].strip(),
        amount=parse_amount(row.get("Debit"), row.get("Credit")),
    )


def rows_to_transactions(rows: list[dict[str, str]]) -> list[Transaction]:
    """Converts a list of CSV row object into a list of Transaction objects"""
    return [row_to_transaction(row) for row in rows]


# Transaction -> LedgerEntry Helpers
def transaction_to_ledger_entry(tx: Transaction, occurrence: int = 0) -> LedgerEntry:
    """Return a LedgerEntry ready for persistence, given a Transaction."""
    return LedgerEntry(
        transaction_date=tx.transaction_date,
        posted_date=tx.posted_date,
        card_no=tx.card_no,
        raw_description=tx.description,
        bank_category=tx.category,
        fingerprint=fingerprint(
            raw_description=tx.description,
            transaction_date=tx.transaction_date,
            amount_cents=int(tx.amount * 100),
            occurrence=occurrence,
        ),
        amount_cents=int(tx.amount * 100),
    )


def transactions_to_ledger_entries(
    txs: list[Transaction], occurrence: int = 0
) -> list[LedgerEntry]:
    """Converts a list of Transaction objects into a list of LedgerEntry objects"""
    return [transaction_to_ledger_entry(tx, occurrence) for tx in txs]
