import datetime
import decimal
import pathlib
import tempfile

import pytest

from src.core.models import LedgerEntry, Status, Transaction
from src.core.utils import ledger_entry_from_tx
from src.ledger import fetch_by_status, insert_transactions, migrate, set_db_path

# --------------------------------------------------------------------------- #
# Fixture - each test gets its own isolated SQLite database.
# --------------------------------------------------------------------------- #


@pytest.fixture
def temp_db():
    """
    Create a temporary SQLite file, point the ledger client at it,
    run the migration, and yield the path.  The TemporaryDirectory
    is cleaned up automatically.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = pathlib.Path(tmpdir) / "ledger_test.db"
        set_db_path(db_path)
        migrate()
        yield db_path  # test can use it if needed


# --------------------------------------------------------------------------- #
# Individual tests
# --------------------------------------------------------------------------- #


def test_db_creation(temp_db):
    """
    After migration the ledger table should exist and be empty.
    """
    # A query against an empty table should return an empty list.
    rows = fetch_by_status("pending")
    assert rows == [], "Table should be empty after migration"


def test_insert_single(temp_db):
    """
    Insert one LedgerEntry and verify it can be fetched.
    """
    tx = Transaction(
        transaction_date=datetime.date(2023, 1, 15),
        posted_date=datetime.date(2023, 1, 16),
        card_no="1234-5678-9012-3456",
        description="Coffee",
        category="Food & Drink",
        amount=decimal.Decimal("3.50"),
    )
    entry = ledger_entry_from_tx(tx)

    insert_transactions([entry])

    fetched = fetch_by_status("pending")
    assert len(fetched) == 1
    fetched_entry = fetched[0]
    assert fetched_entry.card_no == entry.card_no
    assert fetched_entry.fingerprint == entry.fingerprint
    assert fetched_entry.amount_cents == entry.amount_cents
    assert fetched_entry.status == Status.PENDING


def test_insert_multiple_and_fetch(temp_db):
    """
    Insert several entries and confirm all are returned.
    """
    entries = [
        ledger_entry_from_tx(
            Transaction(
                transaction_date=datetime.date(2023, 1, 15) + datetime.timedelta(days=i),
                posted_date=datetime.date(2023, 1, 16) + datetime.timedelta(days=i),
                card_no=f"1234-5678-9012-345{i}",
                description=f"Item {i}",
                category="Misc",
                amount=decimal.Decimal(f"{i}.00"),
            )
        )
        for i in range(3)
    ]

    insert_transactions(entries)

    fetched = fetch_by_status("pending")
    assert len(fetched) == 3
    assert {e.card_no for e in fetched} == {e.card_no for e in entries}


def test_deduplication(temp_db):
    """
    INSERT OR IGNORE should ignore a duplicate fingerprint.
    """
    tx = Transaction(
        transaction_date=datetime.date(2023, 1, 15),
        posted_date=datetime.date(2023, 1, 16),
        card_no="1234-5678-9012-3456",
        description="Duplicate",
        category="Food & Drink",
        amount=decimal.Decimal("2.00"),
    )
    entry = ledger_entry_from_tx(tx)

    # Insert the same entry twice.
    insert_transactions([entry, entry])

    fetched = fetch_by_status("pending")
    assert len(fetched) == 1  # only one row due to deduplication
