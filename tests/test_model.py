import numpy as np
import pandas as pd

from src import model


def make_filings():
    return pd.DataFrame(
        {
            "ticker": ["AAA", "AAA"],
            "form": ["8-K", "4"],
            "filing_date": ["2026-01-10", "2026-01-20"],
        }
    )


def test_split_by_time_never_mixes_dates():
    df = pd.DataFrame({"date": pd.date_range("2026-01-01", periods=10).repeat(2)})
    train, test = model.split_by_time(df, train_fraction=0.7)
    assert train["date"].max() < test["date"].min()
    assert len(train) + len(test) == len(df)


def test_flag_top_k_flags_exactly_k_highest_scores():
    df = pd.DataFrame({"model_score": [0.1, 0.9, 0.5, 0.7]})
    flagged = model.flag_top_k(df, "model_score", 2)
    assert list(flagged) == [False, True, False, True]


def test_filing_flag_window_is_prior_three_days_inclusive():
    days = pd.DataFrame(
        {"ticker": "AAA", "date": pd.to_datetime(["2026-01-09", "2026-01-10", "2026-01-13", "2026-01-14"])}
    )
    out = model.add_filing_flag(days, make_filings())
    assert list(out["filing_nearby"]) == [False, True, True, False]


def test_form_4_does_not_count_as_a_filing():
    days = pd.DataFrame({"ticker": "AAA", "date": pd.to_datetime(["2026-01-20"])})
    out = model.add_filing_flag(days, make_filings())
    assert list(out["filing_nearby"]) == [False]


def test_restrict_to_coverage_drops_days_outside_filing_history():
    filings = pd.DataFrame(
        {"ticker": ["AAA", "AAA"], "form": ["8-K", "10-Q"], "filing_date": ["2026-01-10", "2026-03-10"]}
    )
    days = pd.DataFrame(
        {"ticker": "AAA", "date": pd.to_datetime(["2026-01-05", "2026-01-12", "2026-02-01", "2026-03-11"])}
    )
    out = model.restrict_to_coverage(days, filings)
    assert list(out["date"].dt.strftime("%Y-%m-%d")) == ["2026-02-01"]


def test_obvious_outlier_gets_highest_score():
    rng = np.random.default_rng(0)
    train = pd.DataFrame(
        {
            "abs_z": rng.uniform(0, 1, 200),
            "abs_excess_z": rng.uniform(0, 1, 200),
            "volume_ratio": rng.uniform(0.8, 1.2, 200),
        }
    )
    test = pd.DataFrame(
        {"abs_z": [0.5, 9.0], "abs_excess_z": [0.5, 9.0], "volume_ratio": [1.0, 6.0]}
    )
    scored = model.fit_and_score(train, test)
    assert scored["model_score"].idxmax() == 1