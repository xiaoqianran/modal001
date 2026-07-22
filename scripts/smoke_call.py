#!/usr/bin/env python3
"""对本机可访问的 Modal URL 做冒烟请求，摘要写入证据文件。

用法:
  python scripts/smoke_call.py --kind hello --url https://... --log /tmp/h.log
  python scripts/smoke_call.py --kind embedding --url ... --log ... --times 3
  python scripts/smoke_call.py --kind llm --url ... --log ...
  python scripts/smoke_call.py --kind web_surface --url-ping ... --url-asgi ... --url-wsgi ...
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shared.embed_utils import build_embed_request, extract_embedding_vector
from shared.openai_payloads import build_chat_completion_payload, extract_chat_text


def call_n(label: str, fn, log_path: Path, times: int) -> list[str]:
    lines = [f"=== {label} @ {time.strftime('%Y-%m-%d %H:%M:%S')} ==="]
    results = []
    for i in range(1, times + 1):
        t0 = time.time()
        result = fn(i)
        dt = time.time() - t0
        line = f"--- attempt {i} ({dt:.1f}s) ---\n{result}"
        lines.append(line)
        results.append(result)
        print(result)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {log_path}")
    return results


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument(
        "--kind",
        choices=["hello", "embedding", "llm", "health", "web_ping"],
        required=True,
    )
    p.add_argument("--url", default="", help="服务根 URL")
    p.add_argument("--log", required=True)
    p.add_argument("--timeout", type=float, default=600.0)
    p.add_argument("--times", type=int, default=2)
    args = p.parse_args()
    base = args.url.rstrip("/")
    log_path = Path(args.log)
    times = max(1, args.times)

    if args.kind == "hello":
        if not base:
            raise SystemExit("--url required")

        def fn(i: int) -> str:
            r = httpx.get(f"{base}/", timeout=args.timeout)
            r.raise_for_status()
            data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
            assert data.get("ok") is True or "Hello" in r.text
            # 再打 echo
            er = httpx.post(
                f"{base}/echo",
                json={"message": f"smoke-{i}"},
                timeout=args.timeout,
            )
            er.raise_for_status()
            return f"status={r.status_code} echo={er.json()} root={r.text[:200]}"

        call_n("hello", fn, log_path, times)

    elif args.kind == "health":
        if not base:
            raise SystemExit("--url required")

        def fn(i: int) -> str:
            r = httpx.get(f"{base}/health", timeout=args.timeout)
            r.raise_for_status()
            return f"status={r.status_code} body={r.text[:300]}"

        call_n("health", fn, log_path, times)

    elif args.kind == "web_ping":
        if not base:
            raise SystemExit("--url required")

        def fn(i: int) -> str:
            r = httpx.get(base, timeout=args.timeout)
            r.raise_for_status()
            return f"status={r.status_code} body={r.text[:300]}"

        call_n("web_ping", fn, log_path, times)

    elif args.kind == "embedding":
        if not base:
            raise SystemExit("--url required")

        def fn(i: int) -> str:
            # 单条 + 多条
            payload = build_embed_request(
                [f"modal101 smoke {i}", f"第二条 {i}"], model="default"
            )
            r = httpx.post(f"{base}/embed", json=payload, timeout=args.timeout)
            r.raise_for_status()
            data = r.json()
            vec = extract_embedding_vector(data)
            assert len(vec) > 0
            assert data.get("count", 0) >= 1
            # health
            h = httpx.get(f"{base}/health", timeout=args.timeout)
            h.raise_for_status()
            return (
                f"status={r.status_code} dim={len(vec)} count={data.get('count')} "
                f"head={vec[:6]} health={h.json()}"
            )

        call_n("embedding", fn, log_path, times)

    elif args.kind == "llm":
        if not base:
            raise SystemExit("--url required")

        def fn(i: int) -> str:
            # models 列表
            m = httpx.get(f"{base}/v1/models", timeout=args.timeout)
            m.raise_for_status()
            payload = build_chat_completion_payload(
                f"用不超过十个汉字回答：{i}+{i}等于几？只输出数字。",
                model="llm",
                max_tokens=64,
            )
            r = httpx.post(
                f"{base}/v1/chat/completions",
                json=payload,
                timeout=args.timeout,
            )
            r.raise_for_status()
            data = r.json()
            text = extract_chat_text(data)
            assert text
            h = httpx.get(f"{base}/health", timeout=min(args.timeout, 120))
            return (
                f"status={r.status_code} text={text!r} "
                f"models={m.json()} health={h.text[:200]}"
            )

        call_n("llm", fn, log_path, times)


if __name__ == "__main__":
    main()
