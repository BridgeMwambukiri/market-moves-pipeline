import pandas as pd
import pytest

from src import process_prices


def make_df(closes):
    return pd.DataFrame(
        {"date": pd.date_range("2026-01-01", periods=len(closes)), "close": closes}
    )


def test_daily_return_is_percent_change():
    df = process_prices.compute_features(make_df([100, 110, 99]), window=3)
    assert pd.isna(df.iloc[0]["daily_return"])
    assert df.iloc[1]["daily_return"] == pytest.approx(0.10)
    assert df.iloc[2]["daily_return"] == pytest.approx(-0.10)


def test_z_score_blank_until_window_is_full():
    closes = [100, 101, 100, 101, 100, 101, 100, 101]
    df = process_prices.compute_features(make_df(closes), window=3)
    # first window + 1 rows are blank: 1 for the missing first return,
    # `window` more for the baseline to fill up
    assert df["z_score"].iloc[:4].isna().all()
    assert df["z_score"].iloc[4:].notna().all()


def test_spike_gets_large_z_score():
    closes = [100, 101, 100, 101, 100, 101, 100, 130]
    df = process_prices.compute_features(make_df(closes), window=5)
    assert df.iloc[-1]["z_score"] > 3


def test_load_prices_parses_dates_and_drops_bad_rows(tmp_path):
    csv = tmp_path / "TEST_prices.csv"
    csv.write_text(
        "Date,Close,Volume\n"
        "2026-01-02 00:00:00-05:00,100,5\n"
        "2026-01-02 00:00:00-05:00,100,5\n"
        "2026-01-05 00:00:00-05:00,,7\n"
    )
    df = process_prices.load_prices(csv, "TEST")
    assert len(df) == 1
    assert df.iloc[0]["date"] == pd.Timestamp("2026-01-02")