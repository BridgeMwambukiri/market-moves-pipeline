import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

from src.tickers import EXTRA_CIKS, load_cik_map

RAW_DIR = Path("data/raw")
BASE_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
PAGE_URL = "https://data.sec.gov/submissions/{name}"
SINCE = "2024-11-01"  # a bit before the first price date


def get_headers() -> dict:
    """The SEC requires a User-Agent with your name and email; it lives in .env."""
    load_dotenv()
    return {"User-Agent": os.environ["SEC_USER_AGENT"]}


def _get_json(url: str) -> dict:
    response = requests.get(url, headers=get_headers(), timeout=15)
    response.raise_for_status()  # turns HTTP errors (403, 404, 429...) into exceptions
    return response.json()


def fetch_filings(cik: str) -> dict:
    """Request one company's recent filing history from EDGAR."""
    return _get_json(BASE_URL.format(cik=cik))


def fetch_page(name: str) -> dict:
    """Request one page of older filing history."""
    return _get_json(PAGE_URL.format(name=name))


def pages_to_fetch(data: dict, since: str = SINCE) -> list:
    """Names of older pages that overlap the dates we care about."""
    pages = data["filings"].get("files", [])
    return [p["name"] for p in pages if p["filingTo"] >= since]


def merge_pages(data: dict, pages: list) -> dict:
    """Append rows from older pages onto the main list, column by column."""
    recent = data["filings"]["recent"]
    for page in pages:
        n = len(page["accessionNumber"])
        for key in recent:
            recent[key].extend(page.get(key, [None] * n))
    return data


def save_raw(ticker: str, data: dict) -> Path:
    """Save the untouched JSON so we never re-download while debugging."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / f"{ticker}_filings.json"
    path.write_text(json.dumps(data))
    return path

def ticker_from_path(path: Path) -> str:
    """AAPL_filings.json -> AAPL; XOM__0000034088_filings.json -> XOM"""
    return path.stem.replace("_filings", "").split("__")[0]

if __name__ == "__main__":
    ciks, missing = load_cik_map()
    if missing:
        print("No CIK found for:", ", ".join(missing))

    # Extra entities get their own file so filing URLs keep the right CIK
    jobs = list(ciks.items())
    for ticker, extra in EXTRA_CIKS.items():
        jobs += [(f"{ticker}__{cik}", cik) for cik in extra]

    for label, cik in jobs:
        try:
            data = fetch_filings(cik)
            names = pages_to_fetch(data)
            pages = []
            for name in names:
                time.sleep(0.5)  # stay well under the SEC's rate limit
                pages.append(fetch_page(name))
            data = merge_pages(data, pages)
            path = save_raw(label, data)
            total = len(data["filings"]["recent"]["form"])
            print(f"{label}: {data.get('name')} | {total} filings ({len(names)} extra pages) saved to {path}")
        except Exception as e:
            print(f"{label}: failed ({e})")
        time.sleep(0.5)
