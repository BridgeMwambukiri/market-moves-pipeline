import pandas as pd

from src import digest


def make_prices(rows):
    df = pd.DataFrame(
        rows,
        columns=["ticker", "date", "daily_return", "rolling_volatility", "z_score", "tickers_unusual_today"],
    )
    df["date"] = pd.to_datetime(df["date"])
    df["abs_z"] = df["z_score"].abs()
    return df


def make_filings(rows):
    df = pd.DataFrame(rows, columns=["ticker", "form", "filing_date", "url"])
    df["filing_date"] = pd.to_datetime(df["filing_date"])
    return df


def test_select_moves_keeps_only_the_last_seven_days_and_big_z():
    prices = make_prices([
        ("AAA", "2026-12-16", 0.05, 0.01, 4.0, 1),   # in the window, unusual
        ("BBB", "2026-12-16", 0.01, 0.01, 1.0, 1),   # in the window, ordinary
        ("CCC", "2026-12-01", 0.06, 0.01, 5.0, 1),   # too old
    ])
    out = digest.select_moves(prices, pd.Timestamp("2026-12-17"))
    assert list(out["ticker"]) == ["AAA"]


def test_nearby_filings_respects_the_window():
    filings = make_filings([
        ("AAA", "8-K", "2026-12-15", "u1"),   # 2 days before: counts
        ("AAA", "10-Q", "2026-12-10", "u2"),  # 7 days before: too old
        ("BBB", "8-K", "2026-12-15", "u3"),   # wrong ticker
    ])
    out = digest.nearby_filings(filings, "AAA", pd.Timestamp("2026-12-17"))
    assert list(out["url"]) == ["u1"]


def test_market_wide_day_collapses_into_one_line():
    rows = [(t, "2026-12-16", 0.04, 0.01, 4.0, 5) for t in ["A", "B", "C", "D", "E"]]
    ctx = digest.build_digest(make_prices(rows), make_filings([]), pd.Timestamp("2026-12-17"))
    assert len(ctx["market_wide"]) == 1
    assert ctx["market_wide"][0]["count"] == 5
    assert ctx["with_filing"] == [] and ctx["no_filing"] == []


def test_company_move_gets_its_filing_attached():
    prices = make_prices([("AAA", "2026-12-16", -0.05, 0.01, -4.0, 1)])
    filings = make_filings([("AAA", "8-K", "2026-12-15", "https://example.com/x")])
    ctx = digest.build_digest(prices, filings, pd.Timestamp("2026-12-17"))
    assert ctx["with_filing"][0]["direction"] == "DOWN"
    assert ctx["with_filing"][0]["filings"][0]["form"] == "8-K"


def test_render_includes_ticker_and_disclaimer():
    prices = make_prices([("AAA", "2026-12-16", 0.05, 0.01, 4.0, 1)])
    text = digest.render(digest.build_digest(prices, make_filings([]), pd.Timestamp("2026-12-17")))
    assert "AAA" in text
    assert "Not financial advice" in text