import json
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

# Form types a beginner digest can explain
KEEP_FORMS = {"8-K", "10-Q", "10-K", "4"}

URL_TEMPLATE = "https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{document}"


def parse_filings(ticker: str, data: dict) -> pd.DataFrame:
    """Turn EDGAR's parallel lists into a clean table of filings for one company."""
    recent = data["filings"]["recent"]
    cik = int(data["cik"])  # no leading zeros in archive URLs

    df = pd.DataFrame(
        {
            "ticker": ticker,
            "form": recent["form"],
            "filing_date": recent["filingDate"],
            "accession_number": recent["accessionNumber"],
            "primary_document": recent["primaryDocument"],
        }
    )

    df = df[df["form"].isin(KEEP_FORMS)].copy()
    df["filing_date"] = pd.to_datetime(df["filing_date"])
    df["url"] = [
        URL_TEMPLATE.format(
            cik=cik, accession=acc.replace("-", ""), document=doc
        )
        for acc, doc in zip(df["accession_number"], df["primary_document"])
    ]

    return df.sort_values("filing_date", ascending=False).reset_index(drop=True)


def load_raw(path: Path) -> dict:
    return json.loads(path.read_text())

def ticker_from_path(path: Path) -> str:
    """AAPL_filings.json -> AAPL; XOM__0000034088_filings.json -> XOM"""
    return path.stem.replace("_filings", "").split("__")[0]

if __name__ == "__main__":
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    frames = []
    for path in sorted(RAW_DIR.glob("*_filings.json")):
        ticker = ticker_from_path(path)
        df = parse_filings(ticker, load_raw(path))
        frames.append(df)
        print(f"{ticker}: kept {len(df)} filings")

    combined = pd.concat(frames, ignore_index=True)
    out = PROCESSED_DIR / "filings.csv"
    combined.to_csv(out, index=False)
    print(f"Saved {len(combined)} rows to {out}")