"""驱动 shared.rss_utils。"""

import pytest

from shared.rss_utils import normalize_feed_entries, format_summary_record


def test_normalize_and_limit():
    raw = [
        {"title": "A", "link": "http://a", "summary": "sa"},
        {"title": "B", "link": "http://b", "description": "sb"},
        {"title": "", "summary": ""},  # skip
        {"title": "C", "link": "http://c", "summary": "sc"},
    ]
    out = normalize_feed_entries(raw, limit=2)
    assert len(out) == 2
    assert out[0]["title"] == "A"
    assert out[1]["summary"] == "sb"


def test_format_summary_record():
    rec = format_summary_record(
        {"title": "T", "link": "L"},
        "这是摘要",
        source="http://feed",
    )
    assert rec["ai_summary"] == "这是摘要"
    assert rec["source"] == "http://feed"
    assert "created_at" in rec


def test_format_rejects_empty_summary():
    with pytest.raises(ValueError):
        format_summary_record({"title": "T"}, "  ")
