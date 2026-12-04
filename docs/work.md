# Personal Budget 

## Idea
Creating a local budget visualizer. Powered by Python and LLMs. 

Input - Monthly spending CSVs from Capital One

Output - Properly formatted spending summary month by month

## Checkpoints

0. CSVs with transaction info in and setup project infrastructure
1. Python parses input
**We are here**
2. Store & deduplicate transactions in SQLite
3. LLM cleans fuzzy input
4. LLM categorizes transactions
5. Python verifies LLM work
6. Python visualizes

### 0. CSVs with transaction info in

Downloaded manually from Capital One portal per statement. See: "budget/data"

---

### 0. Setup Project Infrastructure

At this stage, I have prepped contents for checkpoint 1 work.
I localized qwen3:14b and am using that - thinking mode is good, still get good results without it.
Still need to think big picture and prep folder/file architecture.
Then set up the logistics - I want code in this project containerized. 

Container 2 (Dev Container) is built from a Dockerfile and requirements.txt (Python/SQL libraries) in this repo, bridged into Zed via .devcontainer/devcontainer.json with host networking so your code, terminal, and AI agent execute inside Docker while .gitignore excludes local datasets, caches, and .env secrets from Git.

```
budget/
├── data/
│   └── capital_one.csv
├── src/
│   ├── clean_input.py
│   ├── categorize.py
│   └── visualize.py
├── Dockerfile
├── requirements.txt
└── .devcontainer/
    └── devcontainer.json
```

I ran `docker exec -it ollama-global bash` to jump into my LLM container and then `ollama pull qwen3:14b` to download qwen3.
I can remove any model by running `ollama rm <model-name>` in the LLM container.

Need to refresh Zed to make sure it picks up the model after adding, click into AI window on left, press Ctrl+Alt+C, "LLM Providers" -> Configure, scroll down to "Ollama" -> Configure, click refresh where it says "Connected" on bottom right.

---

### [Superseded by [Dev Container Infrastructure](#dev-container-infrastructure)] Development Infrastructure

Working now to setup the infrastructure for development - Docker dev container and hooking up into Zed.
Going to start by building a slim python docker container with a Dockerfile.
Then will connect it to Zed.

Holy moly, difficult.
Took a bit to get set up properly.
Now using a docker-compose.yml file to coordinate the docker stuff, lays foundation for future database/frontend container connections. 
Building through Zed creates a custom image off of the defined `budget-app` image tag and creates an app-dev container called `budget-app-dev`.
When any changes are made to the Dockerfile, you must clear out the container and image so it can be rebuilt properly:

`docker stop budget-app-dev
docker rm budget-app-dev
docker rmi budget-<hashID>-features:latest`

When using Zed, the container will live even after closing the IDE.
The container will start on PC reboot as well.
Zed will save recent projects, open by clicking on the project name in the top left or File > Open Remote > Connect Dev Container.

If needed, you can manually start the container from the .devcontainer info with Ctrl+Shift+P to open the Command Pallete and run "Open dev container". 

----

### Git Integration

Next step should be to get a git repo going. 

Set up SSH auth to git account on local at ~/.ssh and with ~/.gitconfig.
Looking to passthrough SSH_AUTH_SOCK (ssh agent) to the container to handle authentications.
Currently doing through docker-compose.override.yml.

Agent passthrough success, docker container recreated properly.
Git is authenticating properly to github.com.
Noticing now that the Docker container runs with the `root` user.
This can cause file permission errors on the bind mount.
Cleaner to give Docker its own user.
Dev container now set up with its own user `devuser`.
Git auth passthrough working as expected.
Ready to git init in container.

Git repo created at `https://github.com/fchiave/personal-budget`. 

---

### Dev Container Infrastructure

Running into container issues on start up.
Now manually managing container state instead, this cleans up the containerization approach as a whole.

Makefile created to simplify commands as container names vary per build.
Container state now handled through `make` commands: `make up`, `make down`, `make status`, `make clean`.
Stop container when done working with `make down`, start existing container to begin work with `make up`, check container status with `make status`.

When fundamental container changes are made, a new image and container need to be built.
Tear down with `make clean` and use Zed's Command Palette (Ctrl+Shift+P) to run "projects: open dev container". 

---

### 1. Python parses input

Worked on this today.
Initially, I was going to use Pandas but kept running into typing warnings with indexing.
I want to keep things clean so I decided to transition over into a thinner, core python solution: dataclasses.

Data is read in from csvs and each entry is converted to a `Transaction`, seen below.
```python
@dataclass(frozen=True, slots=True)
class Transaction:
    """Normalized, immutable financial transaction record."""

    transaction_date: date
    posted_date: date
    card_no: str
    description: str
    category: str
    amount: Decimal
```
Currently, the data is ingested and creates a `list[Transactions]` to be used in the data pipeline.
In the future, I will have a database that stores these transactions.
This way, I will separate my pipeline, having a flow to ingest data into the database, handling distinct transactions and protecting my history, and a different pipeline to inspect/report the data.

For future reporting and dashboards, I plan to convert `Transaction` records into ***Polars*** Dataframes, that code is saved here for later reference.
```python
# Add import to top of file
from collections.abc import Sequence


def to_dataframe(transactions: Sequence[Transaction]) -> pl.DataFrame:
    """Convert validated transactions into a Polars DataFrame for reporting."""
    return pl.DataFrame(
        transactions,
        schema={
            "transaction_date": pl.Date,
            "posted_date": pl.Date,
            "card_no": pl.String,
            "description": pl.String,
            "category": pl.String,
            "amount": pl.Decimal(scale=2),
        },
    )
```
I removed pandas from the container as well with this change.

---

### Dev Container Build Management

Looking to swap dependency management from `pip` + `requirements.txt` over to `uv` and `pyproject.toml`.
This allows for separation of dependencies between runtime (currently none) and dev tooling (testing, linting).

Dependencies swapped in, container is now built using `uv`, dependencies are handled in a virtual environment stored in `devuser`.
Dependencies are defined in pyproject.toml.

Linting and testing shortcuts are defined in Makefile now.
Run `make test` to run pytest test suite in the dev container.
Run `make lint` to check linting without modifying files.
Run `make format` to auto-fix lint issues and format code.
Run `make check` before committing to run full quality gate (runs lint and test).

CI/CD implemented using GitHub Actions, defined in `.github/workflows/ci.yml`.
The "CI" workflow pulls the latest project code, sets up uv, and runs the linter and testing suite.
This workflow runs on every PR/push to main/dev.

---

### Git Workflow

1. **Branch off `dev`:** Create a new branch prefixed with `feat/` (new functionality) or `chore/` (tooling, dependencies, maintenance) from an up-to-date `dev` branch (`git checkout -b feat/<name>`).
2. **Develop & verify locally:** Build the feature and run `make check` inside the container to verify `ruff` linting/formatting and `pytest` pass.
3. **Open a PR into `dev`:** Push the branch and open a Pull Request targeting `dev`. GitHub Actions will automatically run the CI check suite (`uv sync --locked`, `ruff`, and `pytest`).
4. **Squash and merge:** Once CI is green, squash and merge the PR into `dev` on GitHub.
5. **Clean up locally:** Run `make sync` to switch back to `dev`, pull the squashed commit, prune stale remote branches, and delete the merged local branch.

---

### 2. Store & deduplicate transactions in SQLite

Decided on **SQLite** (`data/ledger.db`) over a separate PostgreSQL Docker service.
Since this is a single-user local tool, SQLite solves all my actual needs without extra container complexity and keeps financial data private. 
As the code is service-agnostic, I can hook in a PosgreSQL Docker service in the future if needed.

Key design notes for database implementation (`feat/sqlite-ledger`):
- **Same-day deduplication:** Compute a SHA-256 `fingerprint` from raw bank fields plus a per-file occurrence counter so identical same-day purchases (e.g., two coffees at the same spot) are both preserved, while re-importing overlapping monthly statements is safely skipped via `INSERT OR IGNORE`.
- **Exact currency storage:** Store `amount_cents` as `INTEGER` (`int(amount * 100)`) instead of `REAL` to prevent floating-point rounding drift.
- **LLM-ready schema:** Keep raw bank fields (`raw_description`, `bank_category`) alongside nullable enrichment columns (`clean_merchant`, `clean_category`, `status`) so `qwen3:14b` only processes newly inserted rows and can be re-run safely if prompts change.

Deciding on folder structure for SQLite db add.
Under src/, I'll have subfolders that encapsulate each "micro-service".
- src/ingest/
- src/ledger/
- src/llm/
- src/report/

Tasks:
1. Define ledger/ package
2. Define LedgerEntry dataclass -- defines what a transaction looks like with strong typing
3. Create a schema.sql
4. Implement migration system
5. Implement fingerprint algorithm
6. Hook up ingestion flow
7. Verify transaction boundaries
8. Add LLM integration columns - clean_merchant, clean_category, status
9. Enumerate `status` lifecycle - pending, categorized, needs_review, verified
10. Add error handling
11. Create unit tests and integration tests
12. Include new unit tests in CI integration
13. Update README with db snippet.

---

1. Define ledger/ package

```
src/
└─ ledger/
   ├─ __init__.py          # expose a tidy API
   ├─ models.py            # Python representation of a ledger row
   ├─ db.py                # connection helpers, migrations, CRUD
   └─ schema.sql           # raw CREATE TABLE / indices
```

\_\_init__.py exposes the clean public API so callers don't have to dig into internal modules.

models.py defines the Python shape of the data.

db.py is the engine that runs the database - connects to sqlite, builds the database from schema.sql, and handles adding/querying transactions as models.py objects.

schema.sql defines the database table - columns, types, constraints, indexes, etc.

---

2. Define LedgerEntry dataclass -- defines what a transaction looks like with strong typing

```python
@dataclass(frozen=True, slots=True)
class LedgerEntry:
    transaction_date: date
    posted_date: date
    card_no: str
    raw_description: str
    bank_category: str | None
    fingerprint: str
    amount_cents: int
    clean_merchant: str | None
    clean_category: str | None
    status: str
```

---

3. Create a schema.sql

Table consists of:
id (PRIMARY KEY), transaction_date, posted_date, card_no, raw_description, bank_category, fingerprint (UNIQUE), amount_cents, clean_merchant, clean_category, status ('pending','categorized','needs_review','verified'), created_at, updated_at

---

4. Implement migration system

Simple migration in db_client.py.
Creates table if it doesn't exist ye as per schema.sql.

---

5. Implement fingerprint algorithm

Doing simple hashing based on [raw_description, transaction-date, amount_centts, occurrence].

---

Files created under ledger/. Created as per LLM suggestions. No testing done yet. Marking as WIP.

Currently reworking project structure. Looking to change to the following:
```
src/
├─ core/
│   ├─ __init__.py          # Re‑exports the data types
│   ├─ models.py            # ----- 1. Domain models (Transaction, LedgerEntry, etc.)
│   ├─ utils.py             # ----- 2. Helpers (CSV -> Transaction, Transaction -> LedgerEntry)
│   └─ fingerprint.py       # ----- 3. Fingerprint Generator utility
│
├─ ingest/
│   ├─ __init__.py          # (optional) re‑exports csv_loader
│   └─ csv_loader.py        # ----- 4. CSV loader that creates Transaction objects
│
└─ ledger/
    ├─ __init__.py          # Re‑exports db_client and any public helpers
    ├─ db_client.py         # ----- 5. SQLite persistence layer (CRUD, migration)
    └─ schema.sql           # ----- 6. Raw SQL table definition
```

General objects now live in src/core.
Ingestion layer purely defines orchestration of utilities.
Ledger layer is a clean SQLite wrapper that exposes API for interaction
Repo is cleaned up and more intentional now.


core/models.py defines:
- `REQUIRED_COLUMNS` for CSV row validation
- `Transaction` as the data type for data coming from csvs
- `LedgerEntry` as the pre-database data type, comes from Transaction

core/utils contains helper functions:
- `validate_csv_row` to ensure that incoming CSV row data is safe to use
- `row[s]_to_transaction[s]` to convert one / a list of CSV rows to one / a list of Transactions objects
- `transaction[s]_to_ledger_entry[ies]` to convert one / a list of Transaction objectts to one / a list of LedgerEntry objectst
- `parse_amount` to calculate the true value of a entry (credit - debit)

ledger/schema.sql defines the db table - columns, types, constraints, indexes, etc.
Table consists of:
- `id` (PRIMARY KEY),
- `transaction_date`, 
- `posted_date`, 
- `card_no`, 
- `raw_description`,
- `bank_category`,
- `fingerprint` (UNIQUE),
- `amount_cents`,
- `clean_merchant`,
- `clean_category`,
- `status` ('pending','categorized','needs_review','verified'),
- `created_at`,
- `updated_at`

ledger/db_client.py runs the database - connects to sqlite, builds the database from schema.sql, and handles adding/querying transactions as models.py objects. It defines:
- `get_conn` to return a new SQLite connection to the database
- `migrate` to create the database from the schema defined at `ledger/schema.sql` if it doesn't already exist
- `insert_transactions` to bulk-insert a sequence of LedgerEntry objects.
- `fetch_by_status` to return rows whose `status` matches the supplied value
- `update_status` to batch-update the status column for a list of entries

Tests live in `tests/` and grouped in files by sub-system (`core`, `ledger`, etc).
Test fixtures live in conftest.py with general
TODO: clean up test_core.py, verify that i'm approaching testing the right way,
