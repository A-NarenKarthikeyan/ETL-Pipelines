import requests
from pipeline import config


def extract(page, limit=config.PAGE_SIZE):
    """Fetch one page of photos from the API and return it as a list of dicts."""
    response = requests.get(
        config.API_URL,
        params={"_page": page, "_limit": limit},
        timeout=config.REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()