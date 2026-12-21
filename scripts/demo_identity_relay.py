#!/usr/bin/env python3
"""
demo_identity_relay.py — 双工号 killer-demo（全部票来自真 Casdoor 密码登录流）：
同一 MCP 端点、同一零参数调用，两个身份 → 两个结果；
再演 越权拒绝 → 权限变更即时生效（改 CRM 角色，票不动）→ 急停撤销。

前置: RS 已起, credentials.env 里有 LAB_USER_A/B 两套账号。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RS = "http://127.0.0.1:60103/mcp"


def login(user_key: str) -> str:
    """scripts/casdoor_login.py --user A -> 打印 access_token"""
    out = subprocess.check_output(
        [str(ROOT / ".venv/bin/python"), str(HERE / "casdoor_login.py"), "--user", user_key, "--quiet-jwt"],
        text=True).strip().splitlines()
    tok = out[-1]
    assert tok.count(".") == 2, f"not a JWT: {tok[:60]}"
    return tok


def call_rs(token: str, tool: str, args: dict | None = None):
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": tool, "arguments": args or {}}}
    headers = {"Authorization": f"Bearer {token}",
               "Accept": "application/json, text/event-stream",
               "Content-Type": "application/json"}
    r = httpx.post(RS, json=payload, headers=headers, timeout=30)
    return r.status_code, r.text


def show(title: str, code: int, body: str, n: int = 700) -> None:
    print(f"\n=== {title} (HTTP {code}) ===\n{body[:n]}")


def main() -> int:
    tok_mgr = login("A")   # manager01
    tok_sls = login("B")   # sales01

    show("manager whoami", *call_rs(tok_mgr, "whoami"))
    show("sales whoami", *call_rs(tok_sls, "whoami"))
    show("manager my_signed_contracts", *call_rs(tok_mgr, "my_signed_contracts"))
    show("sales my_signed_contracts (同一调用不同结果)", *call_rs(tok_sls, "my_signed_contracts"))
    show("manager my_students (campus scope 自动扩)", *call_rs(tok_mgr, "my_students"))
    show("越权靶子: sales peek_other_staff(manager)", *call_rs(tok_sls, "peek_other_staff", {"staff_no": "1001"}))
    show("匿名直连 (期待 401)", *call_rs("junk.token.here", "whoami"))
    show("sales 急停: revoke 自己票", *call_rs(tok_sls, "revoke_my_token"))
    show("急停后再调 (期待被拒)", *call_rs(tok_sls, "whoami"))

    print("\n[demo] done — transcript is your screenshot material; audit in mcp-rs/audit.jsonl")
    return 0


if __name__ == "__main__":
    sys.exit(main())
