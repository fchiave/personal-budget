# workspace/tests/conftest.py
import tempfile
from pathlib import Path

import pytest

from src.ingest.csv_loader import load_csv_rows
from src.ledger import migrate, set_db_path


# --------------------------------------------------------------------------- #
# temp_db fixture - gives each test its own SQLite file
# --------------------------------------------------------------------------- #
@pytest.fixture
def temp_db():
    """Provide a clean SQLite database for each test."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "ledger_test.db"
        set_db_path(db_path)
        migrate()
        yield db_path


# --------------------------------------------------------------------------- #
# Sample CSV fixture - shared by all tests
# --------------------------------------------------------------------------- #
SAMPLE_CSV = Path(__file__).parent / "sample" / "sample_transactions.csv"


@pytest.fixture
def sample_rows() -> list[dict[str, str]]:
    """Return the rows from the bundled sample CSV."""
    return list(load_csv_rows(SAMPLE_CSV))
