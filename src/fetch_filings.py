import json
import time
from pathlib import Path

import requests

# The SEC requires a descriptive User-Agent with your name and contact email
HEADERS = {"User-Agent": "Bridge Mwambukiri mwambukiribridge@gmail.com"}

# Ticker -> CIK (10 digits, zero-padded). Verify these on sec.gov before relying on them.
CIKS = {
    "AAPL": "0000320193",
    "MSFT": "0000789019",
    "JPM": "0000019617",
    "XOM": "0000034088",
    "JNJ": "0000200406",
}

RAW_DIR = Path("data/raw")
BASE_URL = "https://data.sec.gov/submissions/CIK{cik}.json"


def fetch_filings(cik: str) -> dict:
    """Request one company's filing history from EDGAR and return it as a dict."""
    response = requests.get(BASE_URL.format(cik=cik), headers=HEADERS, timeout=15)
    response.raise_for_status()  # turns HTTP errors (403, 404, 429...) into exceptions
    return response.json()


def save_raw(ticker: str, data: dict) -> Path:
    """Save the untouched JSON so we never re-download while debugging."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / f"{ticker}_filings.json"
    path.write_text(json.dumps(data))
    return path


if __name__ == "__main__":
    for ticker, cik in CIKS.items():
        try:
            data = fetch_filings(cik)
            path = save_raw(ticker, data)
            recent = data["filings"]["recent"]
            print(f"{ticker}: {len(recent['form'])} recent filings saved to {path}")
        except Exception as e:
            print(f"{ticker}: failed ({e})")
        time.sleep(0.5)  # stay well under the SEC's rate limit