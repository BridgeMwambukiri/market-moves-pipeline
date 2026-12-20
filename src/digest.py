from pathlib import Path

import pandas as pd
from jinja2 import Environment

PROCESSED_DIR = Path("data/processed")
OUT_DIR = Path("digests")
Z_THRESHOLD = 3
LOOKBACK_DAYS = 3
MARKET_WIDE_MIN = 5  # this many stocks unusual on one day = a market-wide day
MAX_MOVES = 5

# Only forms we can explain in plain English appear in the digest
FORM_NOTES = {
    "8-K": "reports a major company event, such as an earnings release or leadership change",
    "10-Q": "quarterly financial report",
    "10-K": "annual financial report",
}

TEMPLATE = """\
MARKET MOVES DIGEST: week ending {{ week_end }}

THIS WEEK AT A GLANCE
{{ total }} unusual moves flagged across {{ n_tracked }} stocks.
{% if market_wide %}

MARKET-WIDE DAYS
{% for d in market_wide %}
- {{ d.date }}: {{ d.count }} stocks moved unusually at once ({{ d.tickers|join(", ") }}). This looks like a market-wide move, not company news.
{% endfor %}
{% endif %}
{% if with_filing %}

COMPANY MOVES WITH A NEARBY FILING
{% for m in with_filing %}

{{ loop.index }}. {{ m.ticker }}: {{ m.direction }} {{ m.pct }}% on {{ m.date }}
   How unusual: a typical day for this stock moves about +/-{{ m.typical }}%.
   Filed in the prior {{ lookback }} days:
{% for f in m.filings %}
   - {{ f.date }}: {{ f.form }} ({{ f.note }})
     {{ f.url }}
{% endfor %}
{% endfor %}
{% endif %}
{% if no_filing %}

NO 8-K, 10-Q OR 10-K FOUND NEARBY
{% for m in no_filing %}
- {{ m.ticker }}: {{ m.direction }} {{ m.pct }}% on {{ m.date }}. No 8-K, 10-Q or 10-K in the prior {{ lookback }} days, so the cause may be news or the broader market.
{% endfor %}
{% endif %}

Not financial advice. This digest flags unusual price moves and shows SEC filings
released around the same time. Timing does not prove cause.
"""


def load_inputs():
    prices = pd.read_csv(PROCESSED_DIR / "model_features.csv", parse_dates=["date"])
    filings = pd.read_csv(PROCESSED_DIR / "filings.csv", parse_dates=["filing_date"])
    filings = filings[filings["form"].isin(FORM_NOTES)]  # drops Form 4 and anything unexplained
    return prices, filings


def select_moves(prices, week_end, days=7, threshold=Z_THRESHOLD):
    """Unusual days in the 7 days up to week_end, biggest first."""
    start = week_end - pd.Timedelta(days=days)
    week = prices[(prices["date"] > start) & (prices["date"] <= week_end)]
    return week[week["abs_z"] >= threshold].sort_values("abs_z", ascending=False)


def nearby_filings(filings, ticker, date, lookback=LOOKBACK_DAYS):
    """Filings for one ticker in the `lookback` days up to and including `date`."""
    low = date - pd.Timedelta(days=lookback)
    found = filings[
        (filings["ticker"] == ticker)
        & (filings["filing_date"] >= low)
        & (filings["filing_date"] <= date)
    ]
    return found.sort_values("filing_date", ascending=False)


def _fmt_date(ts):
    return ts.strftime("%b %d, %Y")


def build_digest(prices, filings, week_end):
    """Collect everything the template needs into one plain dictionary."""
    moves = select_moves(prices, week_end)
    is_market = moves["tickers_unusual_today"] >= MARKET_WIDE_MIN

    market_wide = [
        {"date": _fmt_date(date), "count": len(g), "tickers": sorted(g["ticker"])}
        for date, g in moves[is_market].groupby("date")
    ]

    with_filing, no_filing = [], []
    for row in moves[~is_market].itertuples():
        found = nearby_filings(filings, row.ticker, row.date)
        item = {
            "ticker": row.ticker,
            "date": _fmt_date(row.date),
            "direction": "UP" if row.daily_return > 0 else "DOWN",
            "pct": f"{abs(row.daily_return) * 100:.1f}",
            "typical": f"{row.rolling_volatility * 100:.1f}",
            "filings": [
                {
                    "date": _fmt_date(f.filing_date),
                    "form": f.form,
                    "note": FORM_NOTES[f.form],
                    "url": f.url,
                }
                for f in found.itertuples()
            ],
        }
        (with_filing if item["filings"] else no_filing).append(item)

    return {
        "week_end": _fmt_date(week_end),
        "total": len(moves),
        "n_tracked": prices["ticker"].nunique(),
        "lookback": LOOKBACK_DAYS,
        "market_wide": market_wide,
        "with_filing": with_filing[:MAX_MOVES],
        "no_filing": no_filing[:MAX_MOVES],
    }


def render(context):
    env = Environment(trim_blocks=True, lstrip_blocks=True)
    return env.from_string(TEMPLATE).render(**context)


if __name__ == "__main__":
    prices, filings = load_inputs()
    week_end = prices["date"].max()
    text = render(build_digest(prices, filings, week_end))
    OUT_DIR.mkdir(exist_ok=True)
    path = OUT_DIR / f"digest_{week_end.date()}.txt"
    path.write_text(text)
    print(text)
    print(f"Saved to {path}")
