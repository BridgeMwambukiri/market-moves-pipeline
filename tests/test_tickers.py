from src import tickers

RAW = {
    "0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."},
    "1": {"cik_str": 19617, "ticker": "JPM", "title": "JPMorgan Chase"},
}


def test_build_cik_map_pads_to_ten_digits():
    found, _ = tickers.build_cik_map(RAW, ["AAPL", "JPM"])
    assert found == {"AAPL": "0000320193", "JPM": "0000019617"}


def test_build_cik_map_reports_missing_tickers():
    found, missing = tickers.build_cik_map(RAW, ["AAPL", "ZZZZ"])
    assert missing == ["ZZZZ"]
    assert "ZZZZ" not in found


def test_ticker_list_has_no_duplicates():
    assert len(tickers.TICKERS) == len(set(tickers.TICKERS))