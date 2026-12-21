# API to PostgreSQL ETL Pipeline

A restartable ETL pipeline that extracts photo records from a paginated REST API, transforms them into database-ready rows, and loads them into PostgreSQL using an idempotent bulk upsert.

Built as part of my Python for Data Engineering learning roadmap.

## Pipeline Flow

```text
REST API (paginated, 100 records per page)
      |
      v
extract()     fetch one page of JSON with requests
      |
      v
transform()   pick fields, reject bad records (logged to a file)
      |
      v
load()        multi-row upsert into PostgreSQL, one transaction per page
      |
      v
checkpoint    save the last successfully loaded page
```

## Features

- **Pagination:** fetches page by page and stops when the API returns an empty page, with a `MAX_PAGES` guard against endless loops.
- **Idempotent load:** `INSERT ... ON CONFLICT (id) DO UPDATE` means re-running the pipeline never creates duplicates.
- **Bulk loading:** one multi-row INSERT per page instead of one statement per row, which is far faster than row-by-row loading.
- **Transactions:** each page is committed as one unit, with `rollback()` and a re-raised error on failure.
- **Parameterized queries:** values are always passed separately from the SQL text, which protects against SQL injection.
- **Checkpointing:** the last loaded page is saved after each commit, so a crashed run resumes where it stopped. The checkpoint is cleared after a successful full run, so the next run starts fresh.
- **Bad-record handling:** records with missing fields are skipped and written, with the reason, to `data/rejected_photos.jsonl`, so nothing is dropped silently.
- **Safe checkpoint writes:** the checkpoint is written to a temporary file and renamed, so a crash can never leave a half-written file.
- **Configuration outside the code:** credentials are read from `data/.env`, and all paths are anchored to the project root.

## Tech Stack

- Python 3.12
- `requests` for API calls
- `pg8000` (pure-Python PostgreSQL driver)
- `python-dotenv` for configuration
- PostgreSQL

## Project Structure

```text
api-to-psql/
|-- pipeline/
|   |-- __init__.py
|   |-- config.py          settings, paths, database connection values
|   |-- extract.py         fetch pages from the API
|   |-- transform.py       reshape records, reject bad ones
|   |-- load.py            connect to PostgreSQL, create table, upsert rows
|   |-- checkpoint.py      checkpoint and rejected-record files
|   `-- main.py            orchestrates the stages
|-- data/
|   `-- .env               credentials (NOT committed)
|-- requirements.txt
|-- .gitignore
`-- README.md
```

Runtime files (`checkpoint_photos.json`, `rejected_photos.jsonl`) are created inside `data/` automatically and are ignored by Git.

## Setup

### 1. Clone and create a virtual environment

```powershell
git clone https://github.com/A-NarenKarthikeyan/ETL-Pipelines.git
cd ETL-Pipelines\api-to-psql
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Create `data/.env`

```text
HOST=localhost
PORT=5432
DB_NAME=your_database_name
USER=your_postgres_user
PASSWORD=your_postgres_password
```

Never commit this file.

The `photos` table is created automatically on the first run (`CREATE TABLE IF NOT EXISTS`), so no manual SQL is needed.

## Run

Run from the project root, the folder that contains `pipeline/`:

```powershell
python -m pipeline.main
```

The `-m` flag runs `pipeline` as a package, which is what makes the imports between modules work. Running `python pipeline/main.py` directly fails with `ModuleNotFoundError`.

Expected output:

```text
page 1: 100 loaded, 0 rejected
page 2: 100 loaded, 0 rejected
...
page 50: 100 loaded, 0 rejected
Run complete, checkpoint cleared. Total time: ~30 s
```

Most of the time goes on the 51 sequential API calls, not on the database.

## Verify in PostgreSQL

```sql
SELECT COUNT(*) FROM photos;               -- 5000
SELECT COUNT(*) FROM photos WHERE albumid = 1;   -- 50
```

Run the pipeline a second time: the count stays at 5000, because the upsert updates existing rows instead of inserting duplicates.

## How Recovery Works

1. After each page is committed, its number is written to `data/checkpoint_photos.json`.
2. If the pipeline crashes, the next run reads the checkpoint and prints `Resuming from page N`.
3. The checkpoint is written only **after** the load succeeds. If a crash happens between the two steps, that page is loaded again, and the upsert makes that harmless.
4. After a complete run the checkpoint is deleted, so the next run refreshes all pages.

To force a fresh run, delete `data/checkpoint_photos.json`.

## Concepts Practised

- REST extraction with timeouts and `raise_for_status()`
- Pagination with a stop-on-empty-page rule
- Parameterized SQL and SQL injection prevention
- Transactions, `commit()`, `rollback()` and atomicity
- Idempotency with primary keys and `ON CONFLICT`
- Bulk insertion and measuring the difference between methods
- Checkpointing and crash recovery
- Handling bad records without hiding them
- Modules, packages and project structure

## Roadmap

- Replace `print` with structured logging
- Retries with exponential backoff and `Retry-After` handling
- Environment-specific configuration
- Unit tests with pytest

## Author

Naren Karthikeyan
