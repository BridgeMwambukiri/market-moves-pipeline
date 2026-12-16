import pandas as pd

from src import load_snowflake


def test_prepare_prices_renames_and_uppercases():
    df = pd.DataFrame(
        {"ticker": ["AAPL"], "date": ["2026-01-02"], "close": [100.0], "z_score": [1.5]}
    )
    out = load_snowflake.prepare_prices(df)
    assert list(out.columns) == ["TICKER", "TRADE_DATE", "CLOSE", "Z_SCORE"]


def test_prepare_prices_turns_nan_into_none():
    df = pd.DataFrame(
        {"ticker": ["AAPL"], "date": ["2026-01-02"], "z_score": [float("nan")]}
    )
    out = load_snowflake.prepare_prices(df)
    assert out.iloc[0]["Z_SCORE"] is None


def test_prepare_filings_parses_dates():
    df = pd.DataFrame({"ticker": ["AAPL"], "filing_date": ["2026-11-05"]})
    out = load_snowflake.prepare_filings(df)
    assert str(out.iloc[0]["FILING_DATE"]) == "2026-11-05"