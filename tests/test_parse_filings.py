import pandas as pd

from src import parse_filings

FAKE_DATA = {
    "cik": "320193",
    "filings": {
        "recent": {
            "form": ["8-K", "424B2", "10-Q"],
            "filingDate": ["2026-11-05", "2026-11-04", "2026-08-01"],
            "accessionNumber": [
                "0000320193-26-000001",
                "0000320193-26-000002",
                "0000320193-26-000003",
            ],
            "primaryDocument": ["a.htm", "b.htm", "c.htm"],
        }
    },
}


def test_keeps_only_wanted_forms():
    df = parse_filings.parse_filings("AAPL", FAKE_DATA)
    assert len(df) == 2
    assert "424B2" not in df["form"].values


def test_sorted_newest_first():
    df = parse_filings.parse_filings("AAPL", FAKE_DATA)
    assert df.iloc[0]["form"] == "8-K"


def test_builds_correct_url():
    df = parse_filings.parse_filings("AAPL", FAKE_DATA)
    assert df.iloc[0]["url"] == (
        "https://www.sec.gov/Archives/edgar/data/320193/000032019326000001/a.htm"
    )


def test_dates_are_real_dates():
    df = parse_filings.parse_filings("AAPL", FAKE_DATA)
    assert pd.api.types.is_datetime64_any_dtype(df["filing_date"])

def test_ticker_from_path_handles_extra_entity_files():
    from pathlib import Path

    assert parse_filings.ticker_from_path(Path("AAPL_filings.json")) == "AAPL"
    assert parse_filings.ticker_from_path(Path("XOM__0000034088_filings.json")) == "XOM"
