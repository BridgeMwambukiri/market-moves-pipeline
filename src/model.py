from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

PROCESSED_DIR = Path("data/processed")
FEATURES = ["abs_z", "abs_excess_z", "volume_ratio"]
TRAIN_FRACTION = 0.7
Z_THRESHOLD = 3
LOOKBACK_DAYS = 3


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Add the market-adjusted feature and drop rows without enough history."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["abs_excess_z"] = df["excess_return"].abs() / df["rolling_volatility"]
    df = df.replace([np.inf, -np.inf], np.nan)
    return df.dropna(subset=FEATURES).reset_index(drop=True)


def split_by_time(df: pd.DataFrame, train_fraction: float = TRAIN_FRACTION):
    """Earlier dates train the model; later dates test it."""
    dates = np.sort(df["date"].drop_duplicates().to_numpy())
    cutoff = dates[int(len(dates) * train_fraction)]
    return df[df["date"] < cutoff].copy(), df[df["date"] >= cutoff].copy()


def fit_and_score(train: pd.DataFrame, test: pd.DataFrame, random_state: int = 42):
    """Fit on the training period, then score each test row (higher = more unusual)."""
    forest = IsolationForest(n_estimators=300, random_state=random_state)
    forest.fit(train[FEATURES])
    test = test.copy()
    test["model_score"] = -forest.score_samples(test[FEATURES])
    return test


def restrict_to_coverage(days: pd.DataFrame, filings: pd.DataFrame, lookback: int = LOOKBACK_DAYS):
    """Keep only days inside each ticker's downloaded filing history."""
    f = filings.copy()
    f["filing_date"] = pd.to_datetime(f["filing_date"])
    cov = f.groupby("ticker")["filing_date"].agg(cov_start="min", cov_end="max").reset_index()
    cov["cov_start"] = cov["cov_start"] + pd.Timedelta(days=lookback)
    merged = days.merge(cov, on="ticker", how="inner")
    keep = (merged["date"] >= merged["cov_start"]) & (merged["date"] <= merged["cov_end"])
    return merged[keep].drop(columns=["cov_start", "cov_end"]).reset_index(drop=True)


def add_filing_flag(days: pd.DataFrame, filings: pd.DataFrame, lookback: int = LOOKBACK_DAYS):
    """True if a non-Form-4 filing landed in the prior `lookback` days (same day counts)."""
    f = filings[filings["form"] != "4"].copy()
    f["filing_date"] = pd.to_datetime(f["filing_date"])
    by_ticker = {
        t: np.sort(g["filing_date"].to_numpy().astype("datetime64[ns]"))
        for t, g in f.groupby("ticker")
    }
    flags = []
    for ticker, g in days.groupby("ticker"):
        fd = by_ticker.get(ticker, np.array([], dtype="datetime64[ns]"))
        dts = g["date"].to_numpy().astype("datetime64[ns]")
        lo = np.searchsorted(fd, dts - np.timedelta64(lookback, "D"), side="left")
        hi = np.searchsorted(fd, dts, side="right")
        flags.append(pd.Series(hi > lo, index=g.index))
    out = days.copy()
    out["filing_nearby"] = pd.concat(flags).reindex(out.index)
    return out


def flag_top_k(df: pd.DataFrame, score_col: str, k: int) -> pd.Series:
    """Flag exactly the k highest-scoring rows."""
    flagged = pd.Series(False, index=df.index)
    flagged.loc[df[score_col].nlargest(k).index] = True
    return flagged


def evaluate(test: pd.DataFrame, threshold: float = Z_THRESHOLD):
    """The rule flags |z| >= threshold; the model flags the same NUMBER of days."""
    rule = test["abs_z"] >= threshold
    model_flag = flag_top_k(test, "model_score", int(rule.sum()))
    return rule, model_flag


def summarize(test: pd.DataFrame, rule: pd.Series, model_flag: pd.Series) -> None:
    groups = {
        "z-score rule": rule,
        "Isolation Forest": model_flag,
        "flagged by both": rule & model_flag,
        "only the rule": rule & ~model_flag,
        "only the model": model_flag & ~rule,
        "neither (baseline)": ~rule & ~model_flag,
    }
    for name, mask in groups.items():
        n = int(mask.sum())
        rate = 100 * test.loc[mask, "filing_nearby"].mean() if n else float("nan")
        print(f"{name:20s} {n:6d} days   {rate:5.1f}% had a filing in the prior {LOOKBACK_DAYS} days")


if __name__ == "__main__":
    df = prepare(pd.read_csv(PROCESSED_DIR / "model_features.csv"))
    filings = pd.read_csv(PROCESSED_DIR / "filings.csv")

    train, test = split_by_time(df)
    print(f"Train: {train['date'].min().date()} to {train['date'].max().date()} ({len(train)} rows)")
    print(f"Test:  {test['date'].min().date()} to {test['date'].max().date()} ({len(test)} rows)")

    test = fit_and_score(train, test)
    test = restrict_to_coverage(test, filings)
    test = add_filing_flag(test, filings)

    rule, model_flag = evaluate(test)
    print()
    summarize(test, rule, model_flag)

    out = test.assign(rule_flag=rule, model_flag=model_flag)
    out.to_csv(PROCESSED_DIR / "model_flags.csv", index=False)
    print(f"\nSaved {len(out)} test rows to {PROCESSED_DIR / 'model_flags.csv'}")
