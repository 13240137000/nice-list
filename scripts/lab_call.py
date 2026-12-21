#!/usr/bin/env python3
"""lab_call.py — 带 initialize 的 MCP 客户端小抄: lab_call.py <staff_no> <tool> [json-args]"""
from __future__ import annotations

import json
import subprocess
import sys

import httpx

RS = "http://127.0.0.1:60103/mcp"
H = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}


def sse_text(body: str) -> str:
    for line in body.splitlines():
        if line.startswith("data:"):
            return line[5:].strip()
    return body


def main() -> int:
    staff = sys.argv[1]
    tool = sys.argv[2]
    args = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
    import os
    if os.environ.get("LAB_TOKEN"):
        tok = os.environ["LAB_TOKEN"].strip()  # reuse a minted token (revocation demo)
    else:
        tok = subprocess.check_output(
            [".venv/bin/python", "scripts/mint_test_token.py", staff], text=True).strip()
    hdr = {**H, "Authorization": f"Bearer {tok}"}

    r = httpx.post(RS, headers=hdr, json={"jsonrpc": "2.0", "id": 0, "method": "initialize",
                   "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "lab-cli", "version": "0"}}}, timeout=30)
    sid = r.headers.get("mcp-session-id")
    hdr2 = {**hdr, "mcp-session-id": sid} if sid else hdr
    if sid:
        httpx.post(RS, headers=hdr2, json={"jsonrpc": "2.0", "method": "notifications/initialized"}, timeout=15)
    r = httpx.post(RS, headers=hdr2, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": tool, "arguments": args}}, timeout=30)
    print(f"HTTP {r.status_code}")
    body = json.loads(sse_text(r.text))
    print(json.dumps(body.get("result", body.get("error")), ensure_ascii=False, indent=1)[:5000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
