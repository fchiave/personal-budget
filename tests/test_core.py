# tests/test_core.py
from datetime import date
from decimal import Decimal

import pytest

from src.core import (
    LedgerEntry,
    Transaction,
    fingerprint,
    parse_amount,
    row_to_transaction,
    transaction_to_ledger_entry,
    transactions_to_ledger_entries,
    validate_csv_row,
)

# --------------------------------------------------------------------------- #
# Sample data
# --------------------------------------------------------------------------- #
SAMPLE_ROW = {
    "Transaction Date": "2026-01-01",
    "Posted Date": "2026-01-02",
    "Card No.": "1234",
    "Description": "TEST",
    "Category": "Food",
    "Debit": "10.00",
    "Credit": "",
}


# --------------------------------------------------------------------------- #
# parse_amount tests
# --------------------------------------------------------------------------- #
def test_parse_amount_debit_negative():
    amt = parse_amount("10.00", None)
    assert amt == Decimal("-10.00")


def test_parse_amount_credit_positive():
    amt = parse_amount(None, "15.50")
    assert amt == Decimal("15.50")


def test_parse_amount_both_empty_raises():
    with pytest.raises(ValueError, match="Both Debit and Credit are empty"):
        parse_amount("", " ")


# --------------------------------------------------------------------------- #
# validate_csv_row tests
# --------------------------------------------------------------------------- #
def test_validate_csv_row_success():
    validate_csv_row(SAMPLE_ROW)


def test_validate_csv_row_missing_column():
    bad_row = {k: v for k, v in SAMPLE_ROW.items() if k != "Debit"}
    with pytest.raises(ValueError, match=r"Row missing columns: \['Debit'\]"):
        validate_csv_row(bad_row)


# --------------------------------------------------------------------------- #
# row_to_transaction tests
# --------------------------------------------------------------------------- #
def test_row_to_transaction_parses_correctly():
    tx = row_to_transaction(SAMPLE_ROW)
    assert isinstance(tx, Transaction)  # <-- type check
    assert tx == Transaction(
        transaction_date=date(2026, 1, 1),
        posted_date=date(2026, 1, 2),
        card_no="1234",
        description="TEST",
        category="Food",
        amount=Decimal("-10.00"),
    )


# --------------------------------------------------------------------------- #
# transaction_to_ledger_entry tests
# --------------------------------------------------------------------------- #
def test_transaction_to_ledger_entry_defaults():
    tx = Transaction(
        transaction_date=date(2026, 1, 1),
        posted_date=date(2026, 1, 2),
        card_no="1234",
        description="TEST",
        category="Food",
        amount=Decimal("-10.00"),
    )
    le = transaction_to_ledger_entry(tx)
    assert isinstance(le, LedgerEntry)  # <-- type check
    assert le.transaction_date == tx.transaction_date
    assert le.posted_date == tx.posted_date
    assert le.card_no == tx.card_no
    assert le.raw_description == tx.description
    assert le.bank_category == tx.category
    assert le.amount_cents == -1000  # -10.00 * 100
    assert le.fingerprint  # non-empty SHA-256 string


# --------------------------------------------------------------------------- #
# transactions_to_ledger_entries tests
# --------------------------------------------------------------------------- #
def test_transactions_to_ledger_entries_list():
    tx1 = Transaction(
        transaction_date=date(2026, 1, 1),
        posted_date=date(2026, 1, 2),
        card_no="1234",
        description="TEST",
        category="Food",
        amount=Decimal("-10.00"),
    )
    tx2 = Transaction(
        transaction_date=date(2026, 1, 3),
        posted_date=date(2026, 1, 4),
        card_no="5678",
        description="ANOTHER",
        category="Bills",
        amount=Decimal("20.00"),
    )
    entries = transactions_to_ledger_entries([tx1, tx2])
    assert isinstance(entries, list)
    assert len(entries) == 2
    assert entries[0].amount_cents == -1000
    assert entries[1].amount_cents == 2000


# --------------------------------------------------------------------------- #
# fingerprint tests
# --------------------------------------------------------------------------- #
def test_fingerprint_deterministic():
    digest = fingerprint(
        raw_description="TEST DESC",
        transaction_date=date(2026, 1, 1),
        amount_cents=12345,
        occurrence=0,
    )
    # Pre-computed hash for the given input
    assert digest == ("05a467eb38a444c54636e2fb09dd396b74008b7bb1a72ec2bd476c98df57f1f5")
