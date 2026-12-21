"""Orchestrates the photos pipeline: extract -> transform -> load, with checkpointing."""
import time

from pipeline import config
from pipeline.extract import extract
from pipeline.transform import transform
from pipeline.load import create_connections, create_db_photos, load
from pipeline.checkpoint import (
    read_checkpoint,
    write_checkpoint,
    clear_checkpoint,
    write_rejected,
)


def main():
    """Run the pipeline, resuming from the last checkpoint if one exists."""
    create_db_photos()                      # safe to run every time (IF NOT EXISTS)
    conn = create_connections()
    start = time.perf_counter()
    completed = False

    try:
        page = read_checkpoint() + 1
        if page > 1:
            print(f"Resuming from page {page}")

        while page <= config.MAX_PAGES:
            data = extract(page)
            if not data:                    # empty page means no more data
                completed = True
                break

            rows, rejected = transform(data)
            if rejected:
                write_rejected(page, rejected)
            if rows:
                load(rows, conn)            # commits inside load

            write_checkpoint(page)          # only after the load succeeded
            print(f"page {page}: {len(rows)} loaded, {len(rejected)} rejected")
            page += 1

        if completed:
            clear_checkpoint()              # next run starts fresh
            elapsed = time.perf_counter() - start
            print(f"Run complete, checkpoint cleared. Total time: {elapsed:.1f} s")
        else:
            print(f"Stopped at MAX_PAGES ({config.MAX_PAGES}) without an empty page; checkpoint kept")
    finally:
        conn.close()


if __name__ == "__main__":
    main()