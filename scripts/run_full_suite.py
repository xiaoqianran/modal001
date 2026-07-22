#!/usr/bin/env python3
"""Modal101 全量测试编排（本地 pytest + modal run + HTTP 冒烟）。

用法（在仓库根）:
  .venv/bin/python scripts/run_full_suite.py
  .venv/bin/python scripts/run_full_suite.py --skip-gpu --skip-heavy
  .venv/bin/python scripts/run_full_suite.py --only unit,modal-light,http

结果写入 --out-dir（默认 /tmp/grok-goal-.../implementer/full_suite）。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = Path("/tmp/grok-goal-e0822994a635/implementer/full_suite")

# 轻量 modal run（无大模型下载）
LIGHT_RUNS = [
    "apps/06_map_spawn.py",
    "apps/07_image_recipes.py",
    "apps/08_secret_volume_dict_queue.py",
    "apps/09_cron_and_retries.py",
    "apps/10_concurrent_batched.py",
    "apps/12_tunnel_sandbox.py",
    "apps/13_cls_parameters.py",
    "apps/15_lifecycle_hooks.py",
    "apps/16_deploy_lookup.py",
]

# 需要 deploy 后测 HTTP 的 URL（workspace seachenxyt）
HTTP_TARGETS = {
    "hello": "https://seachenxyt--modal101-hello-url-fastapi-app.modal.run",
    "embedding": "https://seachenxyt--modal101-embedding-api.modal.run",
    "llm": "https://seachenxyt--modal101-llm-openai-api.modal.run",
    "ping": "https://seachenxyt--modal101-web-surface-ping.modal.run",
    "asgi": "https://seachenxyt--modal101-web-surface-asgi.modal.run/hello",
    "wsgi": "https://seachenxyt--modal101-web-surface-wsgi.modal.run/hello",
    "cron": "https://seachenxyt--modal101-cron-retries-recent-heartbeats.modal.run",
}


def run(cmd: list[str], log: Path, timeout: int = 900) -> dict:
    t0 = time.time()
    print(f"\n>>> {' '.join(cmd)}")
    try:
        p = subprocess.run(
            cmd,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, "PATH": f"{ROOT}/.venv/bin:" + os.environ.get("PATH", "")},
        )
        out = (p.stdout or "") + (p.stderr or "")
        log.write_text(out, encoding="utf-8")
        ok = p.returncode == 0
        # 部分探测脚本用 FAIL 打印但仍 exit 0
        if "FAIL " in out and "SUMMARY" in out:
            # GPU matrix 允许部分失败
            pass
        return {
            "cmd": cmd,
            "ok": ok,
            "code": p.returncode,
            "seconds": round(time.time() - t0, 1),
            "log": str(log),
            "tail": "\n".join(out.strip().splitlines()[-15:]),
        }
    except subprocess.TimeoutExpired as e:
        log.write_text((e.stdout or "") + (e.stderr or "") + "\nTIMEOUT\n", encoding="utf-8")
        return {
            "cmd": cmd,
            "ok": False,
            "code": -1,
            "seconds": round(time.time() - t0, 1),
            "log": str(log),
            "tail": "TIMEOUT",
        }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument(
        "--only",
        default="unit,modal-light,deploy-core,http,gpu,heavy",
        help="逗号分隔阶段",
    )
    ap.add_argument("--skip-gpu", action="store_true")
    ap.add_argument("--skip-heavy", action="store_true")
    args = ap.parse_args()
    stages = {s.strip() for s in args.only.split(",") if s.strip()}
    if args.skip_gpu:
        stages.discard("gpu")
    if args.skip_heavy:
        stages.discard("heavy")

    out: Path = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []
    py = str(ROOT / ".venv/bin/python")
    modal = str(ROOT / ".venv/bin/modal")

    # ---- unit ----
    if "unit" in stages:
        results.append(
            run([py, "-m", "pytest", "tests/", "-q"], out / "unit_pytest.log", 120)
        )

    # ---- modal light ----
    if "modal-light" in stages:
        for app in LIGHT_RUNS:
            name = Path(app).stem
            results.append(
                run([modal, "run", app], out / f"run_{name}.log", 600)
            )

    # ---- deploy core web apps ----
    if "deploy-core" in stages:
        for app in [
            "apps/01_hello_url.py",
            "apps/02_embedding_api.py",
            "apps/03_llm_openai_api.py",
            "apps/04_mcp_tools.py",
            "apps/06_map_spawn.py",
            "apps/09_cron_and_retries.py",
            "apps/11_web_surface.py",
        ]:
            name = Path(app).stem
            results.append(
                run([modal, "deploy", app], out / f"deploy_{name}.log", 600)
            )

    # ---- http smokes ----
    if "http" in stages:
        smoke = [py, "scripts/smoke_call.py"]
        results.append(
            run(
                smoke
                + [
                    "--kind",
                    "hello",
                    "--url",
                    HTTP_TARGETS["hello"],
                    "--log",
                    str(out / "http_hello.log"),
                    "--times",
                    "3",
                ],
                out / "http_hello_runner.log",
                300,
            )
        )
        results.append(
            run(
                smoke
                + [
                    "--kind",
                    "embedding",
                    "--url",
                    HTTP_TARGETS["embedding"],
                    "--log",
                    str(out / "http_embedding.log"),
                    "--times",
                    "3",
                    "--timeout",
                    "900",
                ],
                out / "http_embedding_runner.log",
                900,
            )
        )
        results.append(
            run(
                smoke
                + [
                    "--kind",
                    "llm",
                    "--url",
                    HTTP_TARGETS["llm"],
                    "--log",
                    str(out / "http_llm.log"),
                    "--times",
                    "2",
                    "--timeout",
                    "900",
                ],
                out / "http_llm_runner.log",
                900,
            )
        )
        for key in ("ping", "asgi", "wsgi"):
            results.append(
                run(
                    smoke
                    + [
                        "--kind",
                        "web_ping",
                        "--url",
                        HTTP_TARGETS[key],
                        "--log",
                        str(out / f"http_{key}.log"),
                        "--times",
                        "2",
                    ],
                    out / f"http_{key}_runner.log",
                    180,
                )
            )
        results.append(
            run(
                smoke
                + [
                    "--kind",
                    "web_ping",
                    "--url",
                    HTTP_TARGETS["cron"],
                    "--log",
                    str(out / "http_cron.log"),
                    "--times",
                    "1",
                ],
                out / "http_cron_runner.log",
                120,
            )
        )
        # MCP tool test via modal run
        results.append(
            run(
                [modal, "run", "apps/04_mcp_tools.py::test_tool"],
                out / "mcp_test_tool.log",
                300,
            )
        )

    # ---- gpu matrix ----
    if "gpu" in stages:
        results.append(
            run(
                [modal, "run", "apps/14_gpu_matrix.py", "--which", "ALL"],
                out / "gpu_matrix_all.log",
                900,
            )
        )

    # ---- heavy: RSS ----
    if "heavy" in stages:
        results.append(
            run(
                [modal, "run", "apps/05_rss_summarizer.py", "--limit", "2"],
                out / "rss_run.log",
                900,
            )
        )

    # summary
    summary = {
        "profile_hint": "seachenxyt",
        "stages": sorted(stages),
        "total": len(results),
        "passed": sum(1 for r in results if r["ok"]),
        "failed": sum(1 for r in results if not r["ok"]),
        "results": results,
    }
    (out / "SUMMARY.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    lines = [
        f"# Full suite summary",
        f"passed={summary['passed']} failed={summary['failed']} total={summary['total']}",
        "",
    ]
    for r in results:
        mark = "OK" if r["ok"] else "FAIL"
        lines.append(f"- [{mark}] {r['seconds']}s code={r['code']} {r['cmd']}")
        if not r["ok"]:
            lines.append(f"  tail: {r['tail'][:200]!r}")
    report = "\n".join(lines) + "\n"
    (out / "SUMMARY.md").write_text(report, encoding="utf-8")
    print("\n" + report)
    print(f"Wrote {out / 'SUMMARY.md'}")
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
