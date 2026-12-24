# Market Moves: Unusual Stock Moves and SEC Filings

An automated pipeline that flags unusually large daily moves in 25 large U.S. stocks and shows the SEC filings released around the same dates, so a beginner can see what may have been going on. A weekly digest is emailed by GitHub Actions.

**[Interactive dashboard (Tableau Public)](https://public.tableau.com/app/profile/bridge.mwambukiri/viz/MarketMovesDashboard/Dashboard1)**

![Dashboard](docs/dashboard.png)

## What it does

1. Downloads about two years of daily prices (Yahoo Finance) and each company's filing history (SEC EDGAR API) for 25 stocks.
2. Calculates each day's return and compares it with the stock's own recent pattern to find unusual days.
3. Links each unusual day to any 8-K, 10-Q, or 10-K filed in the three days up to it.
4. Builds a weekly digest, grouping days when many stocks moved together into a single "market-wide" line.
5. Emails the digest every Friday using GitHub Actions.

### Sample digest

```
MARKET MOVES DIGEST: week ending Dec 17, 2026

THIS WEEK AT A GLANCE
4 unusual moves flagged across 25 stocks.

COMPANY MOVES WITH A NEARBY FILING

1. PFE: DOWN 4.9% on Dec 15, 2026
   How unusual: a typical day for this stock moves about +/-1.3%.
   Filed in the prior 3 days:
   - Dec 15, 2026: 8-K (reports a major company event, such as an earnings release or leadership change)
     https://www.sec.gov/Archives/edgar/data/78003/000007800326000139/pfe-20261215.htm

NO 8-K, 10-Q OR 10-K FOUND NEARBY
- CVX: DOWN 5.5% on Dec 11, 2026. ...
```

## Key findings

On dates covered by downloaded filings (25 stocks, about two years):

- **Unusual days were about 2.7 times as likely to follow a filing as ordinary days:** 39.5% of 256 unusual days had an 8-K, 10-Q, or 10-K in the prior 3 days, versus 14.8% of ordinary days.
- **Some days are market-wide, not company news.** On April 9, 2025, 16 of the 25 stocks were flagged at once, so the digest reports a day like that as one line instead of 16 alerts.
- **A machine learning model did not beat a simple rule.** I trained an Isolation Forest on earlier data and tested it on later data. On the test period, both methods flagged 60 days, and about 50% of the flagged days followed a filing for each (50.0% for the rule, 51.7% for the model), versus 13.6% for unflagged days. The difference between the two is well within what chance would produce for a sample this size, so the digest uses the simpler rule.

These results show an association, not a cause. See Limitations below.

## How it works

```
Yahoo Finance prices ──┐
                       ├─> pandas cleaning ─> returns, z-scores, features ─┐
SEC EDGAR filings ─────┘                                                   │
                                                                           ├─> weekly digest ─> email
                                       Snowflake warehouse + SQL analysis ─┘
                                       (used for analysis and the dashboard)
```

- **Unusual day:** the absolute z-score of the day's return is at least 3. The z-score compares the return with the mean and standard deviation of the *previous* 20 trading days, so a day is never judged against a baseline that includes itself.
- **Filing match:** an 8-K, 10-Q, or 10-K filed in the three days up to and including the move. Form 4 insider filings are excluded because they are filed constantly and would inflate the match rate.
- **Market-wide day:** five or more stocks flagged on the same date.
- **Coverage:** comparisons only include dates where a ticker's filing history was actually downloaded.

## Data quality issues I found and fixed

- **Missing history for banks.** JPMorgan files so many routine forms that EDGAR's main list only reached back about a year. The pipeline now also downloads the older pages that overlap the price history.
- **One ticker, two SEC entities.** After a corporate restructuring, the ticker XOM maps to a new SEC entity with a short history, while the older filings sit under the previous one. The pipeline fetches both and keeps them in separate files so filing links stay correct.
- **Look-ahead bias.** The baseline for each day's z-score and volume uses only earlier days.
- **Time-based testing.** The model was trained on earlier dates and tested on later ones, never a random split.

## Limitations

- **Small sample.** 25 stocks and about two years. The 60 flagged days in the model test period give a match rate with a margin of error of roughly 13 percentage points.
- **Association, not cause.** A filing near a big move does not mean the filing caused it. News, analyst changes, and macro events file nothing with the SEC, so many moves have no matching filing.
- **Survivorship bias.** The 25 tickers are well-known companies chosen today, not a random sample of the market.
- **Market-wide moves can still match filings by chance** on days when many companies report earnings together.
- **Unofficial price source.** Prices come from the `yfinance` library, which wraps Yahoo Finance. It is not an official API and can break or be rate limited.
- **Z-scores assume typical behavior.** Stock returns have fatter tails than a normal distribution, so "unusual" days occur more often than a textbook z-score of 3 would suggest (about 2% of days here).
- **The dashboard is a snapshot** built from CSV exports as of Dec 19, 2026. The weekly digest updates itself; the dashboard does not.

## Repository layout

```
src/        pipeline code (fetching, parsing, features, model, digest, email)
tests/      pytest tests (40)
sql/        Snowflake setup and analysis queries (00 to 08)
digests/    generated digests
.github/workflows/weekly-digest.yml   weekly automation
```

## Run it yourself

```bash
git clone https://github.com/BridgeMwambukiri/market-moves-pipeline.git
cd market-moves-pipeline
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```
SEC_USER_AGENT="Your Name your-email@example.com"
DIGEST_EMAIL_USER=...
DIGEST_EMAIL_APP_PASSWORD=...
DIGEST_RECIPIENTS=you@example.com
```

The SEC requires a descriptive `User-Agent` with a contact email. The three `DIGEST_` values are only needed to send email.

Build the data and a digest:

```bash
python -m src.fetch_prices
python -m src.fetch_filings
python src/parse_filings.py
python src/process_prices.py
python -m src.features
python -m src.digest
```

Optional steps:

```bash
python -m src.model          # compare the Isolation Forest with the z-score rule
python -m src.send_digest    # email the latest digest
python -m pytest             # run the tests
```

For the Snowflake analysis, run `sql/00_setup.sql` in a worksheet, add `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_PRIVATE_KEY_PATH`, `SNOWFLAKE_WAREHOUSE`, `SNOWFLAKE_DATABASE`, and `SNOWFLAKE_SCHEMA` to `.env` (the loader uses key-pair authentication), then run `python -m src.load_snowflake`. The weekly GitHub Actions run does not need Snowflake.

## Tech stack

Python, pandas, NumPy, scikit-learn, SQL, Snowflake, Tableau Public, pytest, Jinja2, Git, GitHub Actions.

## Ideas for next steps

- Group stocks by sector so related moves (for example, two energy stocks falling together) show up as one story.
- Track how far each ticker's filing data extends so coverage is exact.
- Cover more tickers.

## Disclaimer and data sources

This project is for education and is not financial advice. Prices come from Yahoo Finance via `yfinance`, and filings come from the SEC's EDGAR system. Neither organization endorses this project.
