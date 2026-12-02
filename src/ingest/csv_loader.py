import csv
from datetime import date
from decimal import InvalidOperation
from pathlib import Path

from src.core import REQUIRED_COLUMNS, Transaction, parse_amount


def load_capital_one_csv(path: Path) -> list[Transaction]:
    """Load and validate a Capital One CSV export into Transaction models."""
    transactions: list[Transaction] = []

    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        # Validate columns
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"Missing required columns: {sorted(missing)}")

        for line_num, row in enumerate(reader, start=2):
            try:
                transactions.append(
                    Transaction(
                        transaction_date=date.fromisoformat(
                            (row["Transaction Date"] or "").strip()
                        ),
                        posted_date=date.fromisoformat((row["Posted Date"] or "").strip()),
                        card_no=(row["Card No."] or "").strip(),
                        description=(row["Description"] or "").strip(),
                        category=(row["Category"] or "").strip(),
                        amount=parse_amount(row["Debit"], row["Credit"]),
                    )
                )
            except (ValueError, InvalidOperation) as exc:
                raise ValueError(f"Line {line_num}: {exc}") from exc

    return transactions
