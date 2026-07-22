# ---
# RSS / 文章抓取 + AI 摘要自动化
#
# 一键:   modal run apps/05_rss_summarizer.py --feed-url https://hnrss.org/frontpage
# 部署定时: modal deploy apps/05_rss_summarizer.py
#   （含每 6 小时 cron + 可选 HTTP 触发）
# ---
"""持续读 RSS，用云端小模型写中文摘要，写入 Volume + 打印日志。

设计:
  - 纯逻辑（规范化条目、格式化记录）在 shared/rss_utils.py，可单测
  - 抓取用 feedparser（轻）
  - 摘要默认用本 App 内 transformers 小模型（不强制依赖 LLM URL）
  - 也可配置 LLM_BASE_URL 走 03 的 OpenAI 兼容接口（文档说明）

没有「AI 持续总结」时最容易缺的是: 定时 schedule + 持久 Volume + 可检查输出。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import modal

APP_ROOT = Path(__file__).resolve().parent.parent
MINUTES = 60
DEFAULT_FEED = "https://hnrss.org/frontpage"
SUMMARIZER_MODEL = "sshleifer/distilbart-cnn-12-6"  # 摘要专用小模型，CPU 可跑

volume = modal.Volume.from_name("modal101-rss-out", create_if_missing=True)
OUT_DIR = Path("/data/summaries")

scraping_image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("feedparser", "httpx", "fastapi[standard]", "pydantic")
    .add_local_dir(str(APP_ROOT / "shared"), remote_path="/root/shared")  # 最后
)

summarizer_image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install(
        "torch==2.5.1",
        "transformers==4.49.0",
        "sentencepiece",
        "protobuf",
    )
    .add_local_dir(str(APP_ROOT / "shared"), remote_path="/root/shared")  # 最后
)

app = modal.App("modal101-rss")


@app.function(image=scraping_image, timeout=2 * MINUTES)
def fetch_feed(feed_url: str = DEFAULT_FEED, limit: int = 5) -> list[dict]:
    """拉取 RSS 并规范化条目。"""
    import sys

    sys.path.insert(0, "/root")
    import feedparser
    from shared.rss_utils import normalize_feed_entries

    parsed = feedparser.parse(feed_url)
    if getattr(parsed, "bozo", False) and not parsed.entries:
        raise RuntimeError(f"RSS 解析失败: {getattr(parsed, 'bozo_exception', '')}")
    raw = []
    for e in parsed.entries:
        raw.append(
            {
                "title": getattr(e, "title", ""),
                "link": getattr(e, "link", ""),
                "summary": getattr(e, "summary", "") or getattr(e, "description", ""),
            }
        )
    return normalize_feed_entries(raw, limit=limit)


@app.cls(image=summarizer_image, cpu=2.0, memory=4096, timeout=10 * MINUTES)
class Summarizer:
    @modal.enter()
    def load(self):
        from transformers import pipeline

        print(f"Loading summarizer {SUMMARIZER_MODEL}")
        self.pipe = pipeline("summarization", model=SUMMARIZER_MODEL)
        print("Summarizer ready")

    @modal.method()
    def summarize(self, text: str, title: str = "") -> str:
        blob = f"{title}. {text}".strip()
        if len(blob) < 40:
            # 太短就直接当摘要，避免模型胡编
            return blob[:500] if blob else title or "(空)"
        # distilbart 对超长输入敏感，截断
        blob = blob[:3000]
        out = self.pipe(blob, max_length=80, min_length=20, do_sample=False)
        summary = out[0]["summary_text"].strip()
        if not summary:
            raise RuntimeError("摘要模型返回空")
        return summary


@app.function(
    image=scraping_image,
    volumes={"/data": volume},
    timeout=15 * MINUTES,
)
def run_once(feed_url: str = DEFAULT_FEED, limit: int = 3) -> list[dict]:
    """抓取 + 摘要 + 写入 Volume。返回记录列表。"""
    import sys

    sys.path.insert(0, "/root")
    from shared.rss_utils import format_summary_record

    entries = fetch_feed.remote(feed_url, limit)
    print(f"fetched {len(entries)} entries from {feed_url}")
    sumer = Summarizer()
    records = []
    for e in entries:
        ai = sumer.summarize.remote(e.get("summary") or e["title"], e["title"])
        rec = format_summary_record(e, ai, source=feed_url)
        records.append(rec)
        print(f"- {rec['title'][:80]}\n  AI: {rec['ai_summary'][:200]}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = OUT_DIR / f"summary_{stamp}.json"
    path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    # 最新一份方便查看
    (OUT_DIR / "latest.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    volume.commit()
    print(f"wrote {path}")
    return records


@app.function(
    image=scraping_image,
    volumes={"/data": volume},
    schedule=modal.Period(hours=6),  # 部署后每 6 小时跑一次
    timeout=15 * MINUTES,
)
def scheduled_job():
    """定时任务入口。"""
    return run_once.remote(DEFAULT_FEED, 3)


@app.function(image=scraping_image, volumes={"/data": volume})
@modal.fastapi_endpoint(method="GET")
def latest():
    """HTTP 查看最近一次摘要（部署后才有 URL）。"""
    latest_path = OUT_DIR / "latest.json"
    if not latest_path.exists():
        return {"ok": False, "message": "还没有摘要，先 modal run 或等 cron"}
    return json.loads(latest_path.read_text(encoding="utf-8"))


@app.local_entrypoint()
def main(feed_url: str = DEFAULT_FEED, limit: int = 3):
    """本机: modal run apps/05_rss_summarizer.py --feed-url ... --limit 3"""
    records = run_once.remote(feed_url, limit)
    print(json.dumps(records, ensure_ascii=False, indent=2))
    print(f"共 {len(records)} 条摘要")
