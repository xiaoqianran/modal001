"""RSS 条目规范化与摘要记录格式化（纯逻辑，便于单测）。"""

from __future__ import annotations

from typing import Any
from datetime import datetime, timezone


def normalize_feed_entries(
    raw_entries: list[dict[str, Any]],
    *,
    limit: int = 5,
) -> list[dict[str, str]]:
    """把 feedparser 风格条目变成统一结构: title/link/summary。"""
    if limit < 1:
        raise ValueError("limit 必须 >= 1")
    out: list[dict[str, str]] = []
    for e in raw_entries:
        title = str(e.get("title") or "").strip()
        link = str(e.get("link") or e.get("id") or "").strip()
        summary = str(
            e.get("summary") or e.get("description") or e.get("content") or ""
        ).strip()
        # content 有时是 list[{value: ...}]
        if not summary and isinstance(e.get("content"), list):
            parts = []
            for c in e["content"]:
                if isinstance(c, dict) and c.get("value"):
                    parts.append(str(c["value"]))
            summary = " ".join(parts).strip()
        if not title and not summary:
            continue
        out.append(
            {
                "title": title or "(无标题)",
                "link": link,
                "summary": summary[:2000],
            }
        )
        if len(out) >= limit:
            break
    return out


def format_summary_record(
    entry: dict[str, str],
    ai_summary: str,
    *,
    source: str = "",
) -> dict[str, str]:
    """生成可写入日志/Volume 的一条摘要记录。"""
    text = (ai_summary or "").strip()
    if not text:
        raise ValueError("ai_summary 不能为空")
    return {
        "title": entry.get("title") or "(无标题)",
        "link": entry.get("link") or "",
        "source": source,
        "ai_summary": text,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
