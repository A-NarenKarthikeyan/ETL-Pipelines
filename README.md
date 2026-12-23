# API to PostgreSQL ETL Pipeline

A restartable ETL pipeline that extracts photo records from a paginated REST API, transforms them into database-ready rows, and loads them into PostgreSQL with an idempotent bulk upsert. It retries temporary failures, logs every run, and resumes from the last good page after a crash.

Built as part of my Python for Data Engineering learning roadmap.

## How it works

```text
REST API (paginated, 100 records per page)
      |
      v
extract()     fetch one page, retry temporary failures with backoff
      |
      v
transform()   pick fields, reject bad records (saved to a file)
      |
      v
load()        multi-row upsert into PostgreSQL, one transaction per page
      |
      v
checkpoint    save the last page that was safely committed
```

Run summary: about 5000 records over 50 pages, roughly one minute, most of it spent waiting for the API.

## Project structure

```text
api-to-psql/
|-- pipeline/
|   |-- config.py          settings, paths, database connection values
|   |-- extract.py         API calls, retries, backoff, Retry-After
|   |-- transform.py       reshape records, reject bad ones
|   |-- load.py            PostgreSQL connection and upsert
|   |-- checkpoint.py      checkpoint and rejected-record files
|   `-- main.py            orchestration, logging setup, exit codes
|-- sql/
|   `-- create_photos.sql  table definition (run once by an admin)
|-- tests/                 pytest suite (fakes for the API and the database)
|-- data/
|   |-- .env               credentials (NOT committed)
|   `-- .env.example       the variables you need, with fake values
|-- pytest.ini
|-- requirements.txt
|-- requirements-dev.txt
`-- README.md
```

## Setup

1. **Install dependencies**

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Database (done once, by an admin).** Create the table by running `sql/create_photos.sql`, then create a limited role for the pipeline:

   ```sql
   CREATE ROLE etl_pipeline LOGIN PASSWORD '<choose-a-strong-password>';
   GRANT CONNECT ON DATABASE <your_database> TO etl_pipeline;
   GRANT USAGE ON SCHEMA public TO etl_pipeline;
   GRANT SELECT, INSERT, UPDATE ON photos TO etl_pipeline;
   ```

3. **Configuration.** Copy `data/.env.example` to `data/.env` and fill in the real values. Never commit `data/.env`.

## Run

From the project root:

```powershell
python -m pipeline.main
```

`-m` runs `pipeline` as a package, which is what makes the imports between modules work. The exit code is `0` on success and `1` on failure, so a scheduler can detect failed runs.

## Design decisions

Each row says what the choice does and which specific failure it prevents.

| Decision | What it does | What failure it prevents |
|---|---|---|
| Idempotent upsert (`ON CONFLICT (id) DO UPDATE`) | Inserts new rows and updates existing ones, keyed on the source `id` | A rerun or a retry creating duplicate rows, or crashing on rows that already exist |
| Checkpoint written after the commit | Saves the last page number only after that page's load has committed | A crash between fetching and loading making the restart skip a page that never reached the database, and restarts redoing finished pages |
| Retry only temporary errors, with backoff | Retries timeouts, connection errors, 429 and 5xx, waiting 1, 2, 4 seconds (or the server's Retry-After). Stops at once on errors like 404 | A short outage or rate limit killing a long run, without wasting time retrying errors that can't fix themselves |
| Skip a few bad records, stop when too many are rejected | Skips records with missing fields and saves them, with the reason, to a rejected file. Stops the run if over 20% of a page is rejected | One bad record killing a 50-page run, and a changed source format silently loading nothing while the run reports success |
| One transaction per page, rollback and re-raise on failure | Commits each page as one unit. On error it rolls back and raises again| A half-saved page after a failure, and a failed page being treated as done so the checkpoint moves past it |
| Least-privilege database role | The pipeline's role can only connect, and select, insert and update on photos. An admin creates the table | A leaked password or a code bug dropping tables, deleting rows or reading other tables |
| Settings and secrets in `.env`, not in code | Reads the password and other settings from data/.env, which is ignored by Git | A password or API key being committed to the repository, where it stays in the history |
| Exit code 1 on failure | After logging the error, exits with status 1 (and 0 on success) | TA scheduler or a person assuming a failed run succeeded, so missing data goes unnoticed |

## Testing

```powershell
pip install -r requirements-dev.txt
python -m pytest
```

The tests use fakes for the API, the database and `time.sleep`, so they need no network, no PostgreSQL and no `.env`, and run in about a second. They cover the retry and `Retry-After` paths, the rollback-and-re-raise rule, and the checkpoint and resume behavior of `main()`.

## Limitations and next steps

- **Full refresh, not incremental.** Every complete run fetches all pages again. For a larger source I would add a watermark (for example an `updated_at` column) saved only after the commit.
- **No scheduling.** The pipeline is run by hand. A scheduler (Task Scheduler, cron or Airflow) would use the exit code to detect failures.
- **Row-by-row bulk loading is replaced by multi-row inserts, but not `COPY`.** For millions of rows, `COPY` into a staging table followed by one merge statement would be faster.
- **Deletes at the source are not detected.** A removed record stays in the table.
- **No integration test** against a real test database. The fakes cannot catch a wrong column name in the SQL.

## Author

Naren Karthikeyan
