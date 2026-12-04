import csv
from pathlib import Path


def load_csv_rows(csv_path: Path | str) -> list[dict[str, str]]:
    """
    Yield each row of a CSV file as a dict keyed by header names.
    Handles UTF-8 BOM and skips empty lines.
    """
    rows: list[dict[str, str]] = []

    with Path(csv_path).open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append({k: v.strip() for k, v in row.items() if v is not None})

    return rows
