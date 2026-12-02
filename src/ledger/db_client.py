# src/ledger/db.py
"""
SQLite ledger persistence layer.

- migrate() → create the table
- insert_transactions() → bulk-insert (ignores duplicates)
- insert_and_return_id() → insert a single row and return its primary key
- fetch_all() → read everything
- fetch_by_status() → read by status (used by the LLM pass)
- fetch_by_fingerprints() → fetch rows by a list of fingerprints (returns a dict)
- update_status() → batch-update rows after enrichment
- update_by_fingerprint() → optional helper that updates without needing the id
"""

import sqlite3
from pathlib import Path

from src.core import LedgerEntry

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

# Path to the SQLite file (relative to the repo root)
DB_PATH = Path("data/ledger.db")

# Path to the raw SQL file
SCHEMA_PATH = Path(__file__).parent / "schema.sql"

# --------------------------------------------------------------------------- #
# Connection helpers
# --------------------------------------------------------------------------- #


def set_db_path(path: Path | str) -> None:
    global DB_PATH
    DB_PATH = Path(path)


def get_conn() -> sqlite3.Connection:
    """Return a new SQLite connection with row_factory enabled."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


# --------------------------------------------------------------------------- #
# Migration
# --------------------------------------------------------------------------- #


def migrate() -> None:
    """Create the ledger table if it does not already exist."""
    sql = SCHEMA_PATH.read_text()
    with get_conn() as conn:
        conn.executescript(sql)
        conn.commit()


# --------------------------------------------------------------------------- #
# CRUD helpers
# --------------------------------------------------------------------------- #


def insert_transactions(entries: list[LedgerEntry]) -> None:
    """
    Bulk-insert a sequence of LedgerEntry objects.

    Uses ``INSERT OR IGNORE`` so that an identical fingerprint
    is never inserted a second time.
    """
    sql = """
    INSERT OR IGNORE INTO ledger (
        transaction_date, posted_date, card_no,
        raw_description, bank_category,
        fingerprint, amount_cents,
        clean_merchant, clean_category, status
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    with get_conn() as conn:
        conn.executemany(sql, (e.to_sql_params() for e in entries))
        conn.commit()


# def insert_and_return_id(entry: LedgerEntry) -> int | None:
#     """
#     Insert a single LedgerEntry and return the auto-generated id.
#
#     SQLite 3.35+ supports RETURNING, but ``lastrowid`` works on all versions.
#     """
#     sql = """
#     INSERT OR IGNORE INTO ledger (
#         transaction_date, posted_date, card_no,
#         raw_description, bank_category,
#         fingerprint, amount_cents,
#         clean_merchant, clean_category, status
#     ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
#     """
#     with get_conn() as conn:
#         cursor = conn.execute(sql, entry.to_sql_params())
#         conn.commit()
#         return cursor.lastrowid  # 0 if the row was ignored


# def fetch_all() -> list[LedgerEntry]:
#     """Return every ledger row as a list of LedgerEntry objects."""
#     sql = "SELECT * FROM ledger ORDER BY transaction_date"
#     with get_conn() as conn:
#         rows = conn.execute(sql).fetchall()
#     return [LedgerEntry.from_sql_row(tuple(r)) for r in rows]


def fetch_by_status(status: str) -> list[LedgerEntry]:
    """Return rows whose `status` matches the supplied value."""
    sql = "SELECT * FROM ledger WHERE status = ? ORDER BY transaction_date"
    with get_conn() as conn:
        rows = conn.execute(sql, (status,)).fetchall()
    return [LedgerEntry.from_sql_row(tuple(r)) for r in rows]


# def fetch_by_fingerprints(fps: list[str]) -> dict[str, LedgerEntry]:
#     """
#     Return a dict mapping fingerprint → LedgerEntry for the supplied list of
#     fingerprints.  Useful for retrieving ids after a bulk insert.
#     """
#     fp_list = list(fps)
#     if not fp_list:
#         return {}
#     placeholders = ",".join("?" for _ in fp_list)
#     sql = f"""
#     SELECT * FROM ledger
#     WHERE fingerprint IN ({placeholders})
#     """
#     with get_conn() as conn:
#         rows = conn.execute(sql, tuple(fp_list)).fetchall()
#     return {r["fingerprint"]: LedgerEntry.from_sql_row(tuple(r)) for r in rows}


def update_status(entries: list[LedgerEntry]) -> None:
    """
    Batch-update status / enrichment columns for a list of entries.

    The `id` field is **not** part of the dataclass by default.
    If you want to use this helper, add `id: int | None = None` to LedgerEntry
    and pass the existing id when creating the object for the update.
    """
    sql = """
    UPDATE ledger SET
        status = ?, clean_merchant = ?, clean_category = ?
    WHERE id = ?
    """
    with get_conn() as conn:
        conn.executemany(
            sql,
            (
                (
                    e.status,
                    e.clean_merchant,
                    e.clean_category,
                    e.id,  # requires an `id` attribute on LedgerEntry
                )
                for e in entries
            ),
        )
        conn.commit()


# --------------------------------------------------------------------------- #
# Optional: update by fingerprint (no id required)
# --------------------------------------------------------------------------- #


# def update_by_fingerprint(entries: list[LedgerEntry]) -> None:
#     """
#     Batch-update status / enrichment columns using the unique fingerprint.
#
#     Useful if you prefer not to store or fetch the primary key.
#     """
#     sql = """
#     UPDATE ledger SET
#         status = ?, clean_merchant = ?, clean_category = ?
#     WHERE fingerprint = ?
#     """
#     with get_conn() as conn:
#         conn.executemany(
#             sql,
#             (
#                 (
#                     e.status,
#                     e.clean_merchant,
#                     e.clean_category,
#                     e.fingerprint,
#                 )
#                 for e in entries
#             ),
#         )
#         conn.commit()
