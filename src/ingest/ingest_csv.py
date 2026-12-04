# scripts/ingest_csv.py
from pathlib import Path

from src.core import (
    rows_to_transactions,
    transactions_to_ledger_entries,
)
from src.ingest import load_csv_rows
from src.ledger import insert_transactions, migrate


def run_ingest(csv_file: str | Path) -> None:
    csv_path = Path(csv_file)
    if not csv_path.exists():
        raise FileNotFoundError(f"{csv_path} does not exist")

    # 1. Load raw rows
    raw_rows = list(load_csv_rows(csv_path))

    # 2. Validate & convert to Transactions
    txs = rows_to_transactions(raw_rows)

    # 3. Convert to LedgerEntry objects
    entries = transactions_to_ledger_entries(txs)

    # 4. Ensure the database is ready
    migrate()

    # 5. Persist
    insert_transactions(entries)

    print(f" Successfully imported {len(entries)} rows from {csv_path.name}")
