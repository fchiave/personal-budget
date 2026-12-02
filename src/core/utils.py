from decimal import Decimal

from src.core import LedgerEntry, Transaction, fingerprint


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


def ledger_entry_from_tx(tx: Transaction, occurrence: int = 0) -> LedgerEntry:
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


# TODO: extract this from csv_loader.py
# def row_to_transaction(row: Dict[str, str]) -> Transaction:
#     """
#     Transform a CSV row (dict of raw strings) into a Transaction instance.
#
#     Expected keys:
#         - Transaction Date
#         - Posted Date
#         - Card No.
#         - Description
#         - Category
#         - Debit
#         - Credit
#     """
