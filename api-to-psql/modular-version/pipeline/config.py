import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

load_dotenv(DATA_DIR / ".env")

API_URL = "https://jsonplaceholder.typicode.com/photos"
PAGE_SIZE = 100
MAX_PAGES = 1000
REQUEST_TIMEOUT = 10

CHECKPOINT_FILE = DATA_DIR / "checkpoint_photos.json"
REJECTED_FILE = DATA_DIR / "rejected_photos.jsonl"

DB_SETTINGS = {
    "host": os.getenv("HOST"),
    "port": int(os.getenv("PORT")),
    "database": os.getenv("DB_NAME"),
    "user": os.getenv("USER"),
    "password": os.getenv("PASSWORD"),
}