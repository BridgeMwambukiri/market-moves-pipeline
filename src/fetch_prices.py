import time
from pathlib import Path

import yfinance as yf

from src.tickers import TICKERS

RAW_DIR = Path("data/raw")


def fetch_prices(ticker: str, period: str = "2y"):
    """Download daily price history for one ticker."""
    df = yf.Ticker(ticker).history(period=period)
    if df.empty:
        raise ValueError(f"No data returned for {ticker}")
    return df


def save_raw(ticker: str, df) -> Path:
    """Save the untouched download so we don't re-hit the API while debugging."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / f"{ticker}_prices.csv"
    df.to_csv(path)
    return path


if __name__ == "__main__":
    for ticker in TICKERS:
        try:
            df = fetch_prices(ticker)
            path = save_raw(ticker, df)
            print(f"{ticker}: {len(df)} rows saved to {path}")
        except Exception as e:
            print(f"{ticker}: failed ({e})")
        time.sleep(1)
