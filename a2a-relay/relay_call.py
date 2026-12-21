#!/usr/bin/env python3
"""
relay_call.py — 身份接力第二跳的执行器（被 service-core 子代理调用）。

关键设计（博文安全章节的核心卖点）:
- **票不进模型上下文**: 本脚本从环境句柄 LAB_TOKEN_HANDLE 指向的文件读 JWT,
  LLM 全程只见工具返回值, 永不见 token 本身。跨 agent 传"句柄", 不传"凭证"。
- 每次调用都带真票打 RS, 由 RS 重新验签+现算权限 —— 接力不降权、不冒名。

用法: relay_call.py <tool_name> [json-args]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import httpx

DEFAULT_HANDLE = Path(__file__).resolve().parent.parent / "mcp-rs" / "credentials.json"
RS = os.environ.get("LAB_RS_URL", "http://127.0.0.1:60103/mcp")
HANDLE = Path(os.environ.get("LAB_TOKEN_HANDLE", str(DEFAULT_HANDLE)))


def _read_token(path: Path) -> str:
    raw = path.read_text().strip()
    if raw.startswith("{"):  # credentials.json 形态
        return json.loads(raw)["access_token"]
    return raw


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: relay_call.py <tool> [json-args]", file=sys.stderr)
        return 2
    tool = sys.argv[1]
    args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    token = _read_token(HANDLE)
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": tool, "arguments": args}}
    hdr = {"Authorization": f"Bearer {token}",
           "Accept": "application/json, text/event-stream",
           "Content-Type": "application/json"}
    # FastMCP streamable-http: 先 initialize 拿 session, 再发工具调用
    with httpx.Client(timeout=30) as c:
        r0 = c.post(RS, headers=hdr, json={"jsonrpc": "2.0", "id": 0, "method": "initialize",
                     "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                "clientInfo": {"name": "relay", "version": "0"}}})
        sid = r0.headers.get("mcp-session-id")
        if sid:
            hdr["mcp-session-id"] = sid
            c.post(RS, headers=hdr, json={"jsonrpc": "2.0", "method": "notifications/initialized"})
        r = c.post(RS, headers=hdr, json=payload)
    print(f"[relay] HTTP {r.status_code}")
    print(r.text[:4000])
    return 0 if r.status_code < 400 else 1


if __name__ == "__main__":
    sys.exit(main())
