-- src/ledger/schema.sql
CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    transaction_date DATE NOT NULL,
    posted_date DATE NOT NULL,
    card_no TEXT NOT NULL,
    raw_description TEXT NOT NULL,

    bank_category TEXT,

    fingerprint TEXT NOT NULL UNIQUE,

    amount_cents INTEGER NOT NULL,

    clean_merchant TEXT,
    clean_category TEXT,

    status TEXT NOT NULL DEFAULT 'pending',
    CHECK (status IN ('pending','categorized','needs_review','verified')),

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_ledger_status ON ledger(status);
CREATE INDEX IF NOT EXISTS idx_ledger_fingerprint ON ledger(fingerprint);
CREATE INDEX IF NOT EXISTS idx_ledger_card_no ON ledger(card_no);
