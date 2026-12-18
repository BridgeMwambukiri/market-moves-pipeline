import os

import requests
from dotenv import load_dotenv

# One list for the whole pipeline: a mix of sectors so moves aren't all one theme
TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "NFLX",  # tech/media
    "JPM", "BAC", "GS",                                               # banks
    "XOM", "CVX",                                                     # energy
    "JNJ", "PFE", "UNH",                                              # health
    "WMT", "COST", "HD", "PG", "KO", "PEP",                           # consumer
    "CAT", "BA", "DIS",                                               # industrial/other
]

CIK_URL = "https://www.sec.gov/files/company_tickers.json"
# Tickers whose filings also sit under an older SEC entity (e.g. after a restructuring)
EXTRA_CIKS = {"XOM": ["0000034088"]}


def build_cik_map(raw: dict, tickers: list):
    """Turn the SEC's ticker file into {ticker: 10-digit CIK}, and list any misses."""
    by_ticker = {row["ticker"].upper(): row["cik_str"] for row in raw.values()}
    found = {t: str(by_ticker[t]).zfill(10) for t in tickers if t in by_ticker}
    missing = [t for t in tickers if t not in by_ticker]
    return found, missing


def load_cik_map(tickers: list = TICKERS):
    """Download the SEC's ticker file and look up CIKs for our tickers."""
    load_dotenv()
    headers = {"User-Agent": os.environ["SEC_USER_AGENT"]}
    response = requests.get(CIK_URL, headers=headers, timeout=15)
    response.raise_for_status()
    return build_cik_map(response.json(), tickers)
