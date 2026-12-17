# API to PostgreSQL Mini ETL Pipeline

A small, restartable ETL pipeline that extracts user data from a paginated REST API, transforms the nested JSON into flat rows, and loads it into PostgreSQL using an idempotent upsert.

Built as part of my Python for Data Engineering learning roadmap (Day 5).

## Pipeline Flow

```text
REST API (paginated)
      |
      v
extract()    -> fetch one page of JSON using requests
      |
      v
transform()  -> select and flatten: id, name, email, street, city
      |
      v
load()       -> upsert into PostgreSQL (one transaction per page)
      |
      v
checkpoint   -> save the last successfully loaded page
```

## Features

- **Pagination:** fetches data page by page and stops when the API returns an empty page.
- **Flattening nested JSON:** pulls `street` and `city` out of the nested `address` object.
- **Parameterized queries:** uses `%s` placeholders, so the pipeline is safe from SQL injection.
- **Idempotent load:** `INSERT ... ON CONFLICT (id) DO UPDATE` means re-running the pipeline never creates duplicate rows.
- **Transactions:** each page is committed as one unit, with `rollback()` on failure.
- **Checkpointing:** the last loaded page is saved to a JSON file, so a crashed run resumes where it stopped instead of starting over.
- **Secrets kept out of code:** database credentials and the API URL are read from a `.env` file.

## Tech Stack

- Python 3.12
- `requests` for API calls
- `pg8000` (pure-Python PostgreSQL driver)
- `python-dotenv` for configuration
- PostgreSQL

## Project Structure

```text
Python For DE/
|-- data/
|   |-- .env                # credentials (NOT committed to git)
|   `-- checkpoint.json     # created automatically at runtime
|-- pipeline.py             # the ETL script
|-- requirements.txt
|-- .gitignore
`-- README.md
```

## Setup

### 1. Clone the repository and create a virtual environment

```powershell
git clone <your-repo-url>
cd <repo-folder>
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Create the configuration file

Create `data/.env` with your own values:

```text
API_URL=https://jsonplaceholder.typicode.com/users
HOST=localhost
PORT=5432
DB_NAME=your_database_name
USER=your_postgres_user
PASSWORD=your_postgres_password
```

Never commit this file.

### 4. Create the target table (run once)

```sql
CREATE TABLE IF NOT EXISTS users (
    id     INTEGER PRIMARY KEY,
    name   VARCHAR(100),
    email  VARCHAR(100),
    street VARCHAR(100),
    city   VARCHAR(100)
);
```

## Run

```powershell
python pipeline.py
```

Expected output (the API has 10 users and the page size is 3):

```text
page1 loaded:3 rows
page2 loaded:3 rows
page3 loaded:3 rows
page4 loaded:1 rows
```

Run it a second time: the row count stays at 10, because the upsert updates existing rows instead of inserting duplicates.

## Verify in PostgreSQL

```sql
SELECT COUNT(*) FROM users;        -- 10
SELECT * FROM users WHERE id = 1;  -- Leanne Graham, Kulas Light, Gwenborough
```

## How Recovery Works

1. After each page is committed to the database, its page number is written to `data/checkpoint.json`.
2. If the pipeline crashes, the next run reads the checkpoint and resumes from the following page.
3. The checkpoint is written only **after** the load succeeds. If a crash happens between the two steps, that page is simply loaded again, and the upsert makes that harmless.

To force a full fresh run, delete `data/checkpoint.json`.

## Key Concepts Practised

- REST API extraction with `requests`, timeouts and `raise_for_status()`
- Pagination with a stop-on-empty-page rule
- Parameterized SQL and SQL injection prevention
- Transactions, `commit()` and `rollback()`, atomicity
- Idempotency with primary keys and `ON CONFLICT`
- Checkpointing and crash recovery

## Possible Improvements

- Reset the checkpoint after a successful full run
- Skip and log bad records instead of failing the whole run
- Add structured logging
- Retry with exponential backoff and `Retry-After` handling
- Unit tests with pytest
- Split into modules (`extract.py`, `transform.py`, `load.py`) with a `main()`

## Author

Naren Karthikeyan
