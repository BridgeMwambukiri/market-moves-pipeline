from src import fetch_filings


def make_data():
    return {
        "filings": {
            "recent": {
                "form": ["8-K"],
                "filingDate": ["2026-12-01"],
                "accessionNumber": ["a1"],
                "primaryDocument": ["a.htm"],
            },
            "files": [
                {"name": "old-001.json", "filingFrom": "2025-01-01", "filingTo": "2025-12-01"},
                {"name": "old-002.json", "filingFrom": "2015-01-01", "filingTo": "2020-12-31"},
            ],
        }
    }


def test_pages_to_fetch_skips_pages_before_cutoff():
    assert fetch_filings.pages_to_fetch(make_data(), since="2024-11-01") == ["old-001.json"]


def test_pages_to_fetch_handles_no_extra_pages():
    data = make_data()
    del data["filings"]["files"]
    assert fetch_filings.pages_to_fetch(data) == []


def test_merge_pages_appends_rows():
    page = {
        "form": ["10-Q", "4"],
        "filingDate": ["2025-05-01", "2025-04-01"],
        "accessionNumber": ["a2", "a3"],
        "primaryDocument": ["b.htm", "c.xml"],
    }
    recent = fetch_filings.merge_pages(make_data(), [page])["filings"]["recent"]
    assert len(recent["form"]) == 3
    assert len(recent["filingDate"]) == 3


def test_merge_pages_pads_missing_columns():
    data = make_data()
    data["filings"]["recent"]["items"] = ["2.02"]
    page = {
        "form": ["10-Q"],
        "filingDate": ["2025-05-01"],
        "accessionNumber": ["a2"],
        "primaryDocument": ["b.htm"],
    }
    recent = fetch_filings.merge_pages(data, [page])["filings"]["recent"]
    assert recent["items"] == ["2.02", None]