import pandas as pd
import pytest

from src import fetch_prices


class FakeTicker:
    """Stands in for yfinance so tests never hit the internet."""

    def __init__(self, df):
        self._df = df

    def history(self, period):
        return self._df


def test_fetch_prices_raises_on_empty_data(monkeypatch):
    monkeypatch.setattr(fetch_prices.yf, "Ticker", lambda t: FakeTicker(pd.DataFrame()))
    with pytest.raises(ValueError):
        fetch_prices.fetch_prices("FAKE")


def test_fetch_prices_returns_data(monkeypatch):
    fake_df = pd.DataFrame({"Close": [1.0, 2.0]})
    monkeypatch.setattr(fetch_prices.yf, "Ticker", lambda t: FakeTicker(fake_df))
    result = fetch_prices.fetch_prices("AAPL")
    assert len(result) == 2


def test_save_raw_writes_csv(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch_prices, "RAW_DIR", tmp_path)
    df = pd.DataFrame({"Close": [1.0, 2.0]})
    path = fetch_prices.save_raw("AAPL", df)
    assert path.exists()
    assert path.name == "AAPL_prices.csv"