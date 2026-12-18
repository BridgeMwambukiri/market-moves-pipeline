from pathlib import Path

import pandas as pd

PROCESSED_DIR = Path("data/processed")
WINDOW = 20


def add_features(prices: pd.DataFrame, window: int = WINDOW) -> pd.DataFrame:
    """Add market-aware and volume features to the per-stock price table."""
    df = prices.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["ticker", "date"]).reset_index(drop=True)

    # How much did the whole market move that day, and how far did this stock stray?
    df["market_return"] = df.groupby("date")["daily_return"].transform("mean")
    df["excess_return"] = df["daily_return"] - df["market_return"]

    # Volume vs. the PRIOR `window` days (shift(1) keeps today out of its own baseline)
    prior_volume = df.groupby("ticker")["volume"].transform(
        lambda s: s.shift(1).rolling(window).mean()
    )
    df["volume_ratio"] = df["volume"] / prior_volume

    # How many stocks were unusual on this date? High = probably a market-wide day.
    df["abs_z"] = df["z_score"].abs()
    df["unusual_flag"] = (df["abs_z"] >= 3).astype(int)
    df["tickers_unusual_today"] = df.groupby("date")["unusual_flag"].transform("sum")
    return df


if __name__ == "__main__":
    prices = pd.read_csv(PROCESSED_DIR / "prices_features.csv")
    out = add_features(prices)
    out_path = PROCESSED_DIR / "model_features.csv"
    out.to_csv(out_path, index=False)

    busiest = out.groupby("date")["unusual_flag"].sum().sort_values(ascending=False).head(5)
    print("Dates with the most unusual stocks:")
    print(busiest)
    print(f"Saved {len(out)} rows to {out_path}")
