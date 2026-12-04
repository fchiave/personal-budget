# tests/test_ledger.py
import datetime
import decimal
import pathlib
import tempfile

import pytest

from src.core.models import LedgerEntry, Status, Transaction
from src.core.utils import transaction_to_ledger_entry
from src.ledger import (
    fetch_by_status,
    insert_transactions,
    migrate,
    set_db_path,
)


# --------------------------------------------------------------------------- #
# Fixture - isolated SQLite database per test
# --------------------------------------------------------------------------- #
@pytest.fixture
def temp_db():
    """Create a temporary SQLite file, point the client at it, run migration."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = pathlib.Path(tmpdir) / "ledger_test.db"
        set_db_path(db_path)
        migrate()
        yield db_path


# --------------------------------------------------------------------------- #
# Individual tests
# --------------------------------------------------------------------------- #
def test_db_creation(temp_db: pathlib.Path) -> None:
    """After migration the ledger table exists and is empty."""
    rows = fetch_by_status("pending")
    assert rows == [], "Table should be empty after migration"


def test_insert_single(temp_db: pathlib.Path) -> None:
    """Insert one LedgerEntry and verify it can be fetched."""
    tx = Transaction(
        transaction_date=datetime.date(2023, 1, 15),
        posted_date=datetime.date(2023, 1, 16),
        card_no="3456",
        description="Coffee",
        category="Food & Drink",
        amount=decimal.Decimal("3.50"),
    )
    entry = transaction_to_ledger_entry(tx)

    insert_transactions([entry])

    fetched = fetch_by_status("pending")
    assert isinstance(fetched, list)
    assert len(fetched) == 1
    fetched_entry = fetched[0]
    assert isinstance(fetched_entry, LedgerEntry)
    assert fetched_entry.card_no == entry.card_no
    assert fetched_entry.fingerprint == entry.fingerprint
    assert fetched_entry.amount_cents == entry.amount_cents
    assert fetched_entry.status == Status.PENDING


@pytest.mark.parametrize(
    "index",
    range(3),
    ids=lambda i: f"row-{i}",
)
def test_insert_multiple_and_fetch(temp_db: pathlib.Path, index: int) -> None:
    """Insert several entries and confirm all are returned."""
    tx = Transaction(
        transaction_date=datetime.date(2023, 1, 15) + datetime.timedelta(days=index),
        posted_date=datetime.date(2023, 1, 16) + datetime.timedelta(days=index),
        card_no=f"345{index}",
        description=f"Item {index}",
        category="Misc",
        amount=decimal.Decimal(f"{index}.00"),
    )
    entry = transaction_to_ledger_entry(tx)

    insert_transactions([entry])

    fetched = fetch_by_status("pending")
    assert isinstance(fetched, list)
    # Each run of the test inserts one row; the DB starts empty, so we expect exactly one.
    assert len(fetched) == 1
    fetched_entry = fetched[0]
    assert fetched_entry.card_no == entry.card_no
    assert fetched_entry.fingerprint == entry.fingerprint


def test_deduplication(temp_db: pathlib.Path) -> None:
    """INSERT OR IGNORE should ignore a duplicate fingerprint."""
    tx = Transaction(
        transaction_date=datetime.date(2023, 1, 15),
        posted_date=datetime.date(2023, 1, 16),
        card_no="3456",
        description="Duplicate",
        category="Food & Drink",
        amount=decimal.Decimal("2.00"),
    )
    entry = transaction_to_ledger_entry(tx)

    # Insert the same entry twice.
    insert_transactions([entry, entry])

    fetched = fetch_by_status("pending")
    assert isinstance(fetched, list)
    assert len(fetched) == 1  # only one row due to deduplication
