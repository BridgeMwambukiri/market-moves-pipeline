from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
WINDOW = 20  # trading days used as the "recent normal" baseline


def load_prices(path: Path, ticker: str) -> pd.DataFrame:
    """Read one raw price CSV and return a clean date/close/volume table."""
    df = pd.read_csv(path)
    # yfinance dates carry a timezone; convert to plain calendar dates
    df["date"] = pd.to_datetime(df["Date"], utc=True).dt.tz_localize(None).dt.normalize()
    df = df.rename(columns={"Close": "close", "Volume": "volume"})
    df = df[["date", "close", "volume"]]
    df = df.dropna(subset=["close"]).drop_duplicates(subset="date")
    df.insert(0, "ticker", ticker)
    return df.sort_values("date").reset_index(drop=True)


def compute_features(df: pd.DataFrame, window: int = WINDOW) -> pd.DataFrame:
    """Add daily return, rolling volatility, and a z-score for each day."""
    df = df.sort_values("date").copy()
    df["daily_return"] = df["close"].pct_change()

    # shift(1): the baseline uses only PRIOR days, so today can't judge itself
    prior = df["daily_return"].shift(1)
    baseline_mean = prior.rolling(window).mean()
    baseline_std = prior.rolling(window).std()

    df["rolling_volatility"] = baseline_std
    df["z_score"] = (df["daily_return"] - baseline_mean) / baseline_std
    return df


if __name__ == "__main__":
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    frames = []
    for path in sorted(RAW_DIR.glob("*_prices.csv")):
        ticker = path.stem.replace("_prices", "")
        df = compute_features(load_prices(path, ticker))
        frames.append(df)
        biggest = df.loc[df["z_score"].abs().idxmax()]
        print(
            f"{ticker}: {len(df)} days, biggest outlier "
            f"{biggest['date'].date()} (z = {biggest['z_score']:.1f})"
        )

    combined = pd.concat(frames, ignore_index=True)
    out = PROCESSED_DIR / "prices_features.csv"
    combined.to_csv(out, index=False)
    print(f"Saved {len(combined)} rows to {out}")