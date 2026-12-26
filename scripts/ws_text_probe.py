"""Minimal WS text probe against a running skydive-agent brain (dry-run by default).

Usage: .venv/Scripts/python.exe scripts/ws_text_probe.py "click the search box" [--live]
Sends session.create + input.text.append, prints events until task.completed / timeout.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import time

import websockets


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("text")
    ap.add_argument("--url", default="ws://127.0.0.1:8790/v1/session")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--seconds", type=float, default=90.0)
    args = ap.parse_args()

    async with websockets.connect(args.url, max_size=None) as ws:
        await ws.send(json.dumps({
            "type": "session.create",
            "data": {
                "modes": ["drive", "dry-run"],
                "mode": "drive" if args.live else "dry-run",
                "displays": [{"id": 1}],
                "live": True,
                "capabilities": ["text"],
            },
        }))
        await ws.send(json.dumps({"type": "input.text.append", "data": {"text": args.text}}))
        t0 = time.time()
        while time.time() - t0 < args.seconds:
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=1.0)
            except asyncio.TimeoutError:
                continue
            if isinstance(raw, bytes):
                continue
            try:
                ev = json.loads(raw)
            except Exception:
                print("RAW", raw[:200])
                continue
            t = ev.get("type")
            d = ev.get("data") or {}
            summary = json.dumps(d, ensure_ascii=False)[:220]
            print(f"[{time.time() - t0:6.2f}s] {t} {summary}", flush=True)
            if t in ("task.completed", "task.stopped", "error"):
                break


if __name__ == "__main__":
    asyncio.run(main())
