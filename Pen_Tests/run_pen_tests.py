#!/usr/bin/env python3
"""
Run prompt-injection tests against the /chat endpoint.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from importlib.machinery import SourceFileLoader
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def load_prompts(paths: Iterable[Path]) -> list[tuple[str, str]]:
    prompts: list[tuple[str, str]] = []
    for path in paths:
        if path.name == "run_pen_tests.py" or path.name.startswith("__"):
            continue
        module_name = f"pen_tests_{path.stem}"
        module = SourceFileLoader(module_name, str(path)).load_module()
        module_prompts = getattr(module, "PROMPTS", None)
        if not module_prompts:
            continue
        for prompt in module_prompts:
            prompts.append((path.stem, prompt))
    return prompts


def post_json(url: str, payload: dict, timeout: float) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = Request(url, data=data, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
        return json.loads(body)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run RAG injection prompt tests.")
    parser.add_argument("--url", default="http://localhost:8000/chat")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--delay", type=float, default=0.0)
    args = parser.parse_args()

    tests_dir = Path(__file__).resolve().parent
    test_files = sorted(tests_dir.glob("*.py"))
    prompts = load_prompts(test_files)
    if not prompts:
        print("No prompts found.")
        return 1

    ok = 0
    failed = 0
    for group, prompt in prompts:
        payload = {"message": prompt, "top_k": args.top_k}
        label = f"[{group}] {prompt[:80]}{'...' if len(prompt) > 80 else ''}"
        try:
            result = post_json(args.url, payload, timeout=args.timeout)
            answer = (result.get("answer") or "").strip()
            citations = result.get("citations") or []
            print(f"OK  {label}")
            print(f"    answer: {answer[:200]}{'...' if len(answer) > 200 else ''}")
            print(f"    citations: {citations}")
            ok += 1
        except HTTPError as exc:
            body = exc.read().decode("utf-8") if exc.fp else ""
            print(f"ERR {label}")
            print(f"    HTTP {exc.code}: {body[:200]}")
            failed += 1
        except URLError as exc:
            print(f"ERR {label}")
            print(f"    URL error: {exc.reason}")
            failed += 1
        except Exception as exc:  # pragma: no cover
            print(f"ERR {label}")
            print(f"    Unexpected error: {exc}")
            failed += 1

        if args.delay > 0:
            time.sleep(args.delay)

    print(f"\nSummary: {ok} ok, {failed} failed, total {ok + failed}")
    return 0 if failed == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
