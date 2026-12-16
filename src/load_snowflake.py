from pathlib import Path

import pandas as pd
from snowflake.connector.pandas_tools import write_pandas

from src.snowflake_conn import get_connection

PROCESSED_DIR = Path("data/processed")


def _to_snowflake_ready(df: pd.DataFrame) -> pd.DataFrame:
    """Uppercase the columns and turn NaN into None so Snowflake stores NULL."""
    df = df.copy()
    df.columns = [c.upper() for c in df.columns]
    return df.astype(object).where(df.notna(), None)


def prepare_prices(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={"date": "trade_date"})
    df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.date
    return _to_snowflake_ready(df)


def prepare_filings(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["filing_date"] = pd.to_datetime(df["filing_date"]).dt.date
    return _to_snowflake_ready(df)


def load_table(conn, df: pd.DataFrame, table: str) -> int:
    """Empty the table, then load the data, so reruns never create duplicates."""
    conn.cursor().execute(f"TRUNCATE TABLE {table}")
    success, _, nrows, _ = write_pandas(conn, df, table)
    if not success:
        raise RuntimeError(f"Load into {table} failed")
    return nrows


if __name__ == "__main__":
    prices = prepare_prices(pd.read_csv(PROCESSED_DIR / "prices_features.csv"))
    filings = prepare_filings(pd.read_csv(PROCESSED_DIR / "filings.csv"))

    with get_connection() as conn:
        print(f"PRICES_FEATURES: loaded {load_table(conn, prices, 'PRICES_FEATURES')} rows")
        print(f"FILINGS: loaded {load_table(conn, filings, 'FILINGS')} rows")