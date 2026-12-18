import pandas as pd
import pytest

from src import features


def make_rows(rows):
    return pd.DataFrame(
        rows, columns=["ticker", "date", "volume", "daily_return", "z_score"]
    )


def test_volume_ratio_uses_only_prior_days():
    volumes = [100, 100, 100, 100, 1000]
    rows = [("AAA", f"2026-01-0{i}", v, 0.0, 0.0) for i, v in enumerate(volumes, start=1)]
    df = features.add_features(make_rows(rows), window=3)
    assert df.iloc[3]["volume_ratio"] == pytest.approx(1.0)
    assert df.iloc[4]["volume_ratio"] == pytest.approx(10.0)


def test_excess_return_is_move_minus_market_average():
    rows = [
        ("AAA", "2026-01-05", 100, 0.04, 0.0),
        ("BBB", "2026-01-05", 100, 0.00, 0.0),
    ]
    df = features.add_features(make_rows(rows))
    assert df.iloc[0]["excess_return"] == pytest.approx(0.02)
    assert df.iloc[1]["excess_return"] == pytest.approx(-0.02)


def test_counts_unusual_tickers_per_date():
    rows = [
        ("AAA", "2026-01-05", 100, 0.05, 4.0),
        ("BBB", "2026-01-05", 100, -0.04, -3.5),
        ("CCC", "2026-01-05", 100, 0.00, 1.0),
    ]
    df = features.add_features(make_rows(rows))
    assert (df["tickers_unusual_today"] == 2).all()