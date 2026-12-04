# tests/test_ingest.py
from pathlib import Path

from src.core import transaction_to_ledger_entry
from src.core.utils import row_to_transaction
from src.ingest import run_ingest
from src.ledger import fetch_by_status


# --------------------------------------------------------------------------- #
# Tests
# --------------------------------------------------------------------------- #
def test_ingest_single_file(temp_db: Path, sample_rows) -> None:
    """Run the ingestion pipeline on the bundled sample CSV."""
    csv_path = Path(__file__).parent / "sample" / "sample_transactions.csv"

    run_ingest(csv_path)

    db_query_results = fetch_by_status("pending")
    db_by_fingerprint = {entry.fingerprint: entry for entry in db_query_results}
    unique_fps = {entry.fingerprint for entry in db_query_results}
    assert len(db_query_results) == len(unique_fps)

    for sample in sample_rows:
        sample_ledger = transaction_to_ledger_entry(row_to_transaction(sample))
        db_ledger_entry = db_by_fingerprint.get(sample_ledger.fingerprint)

        assert db_ledger_entry is not None

        assert db_ledger_entry.raw_description == sample_ledger.raw_description
        assert db_ledger_entry.transaction_date == sample_ledger.transaction_date
        assert db_ledger_entry.posted_date == sample_ledger.posted_date
        assert db_ledger_entry.card_no == sample_ledger.card_no
        assert db_ledger_entry.bank_category == sample_ledger.bank_category
        assert db_ledger_entry.amount_cents == sample_ledger.amount_cents
