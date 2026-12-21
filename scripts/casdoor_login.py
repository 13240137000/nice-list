#!/usr/bin/env python3
"""
casdoor_login.py — 用密码换 Casdoor token, 把 access_token 落盘给 RS 客户端用。
用法: 从 credentials.env 读 CASDOOR_USER/CASDOOR_PASS (不进 git/日志)。
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV_FILE = HERE / "credentials.env"

CASDOOR = os.environ.get("LAB_CASDOOR", "http://127.0.0.1:60104")
ORG = os.environ.get("LAB_CASDOOR_ORG", "relay-lab")
APP = os.environ.get("LAB_CASDOOR_APP", "app-relay-lab")


def load_env() -> dict:
    d = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                d[k.strip()] = v.strip()
    return d


def post_json(url: str, payload: dict, headers: dict | None = None) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **(headers or {})}, method="POST")
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())


def main() -> int:
    env = load_env()
    # --user A|B 选账号; 默认 A
    slot = "B" if "--user" in sys.argv and sys.argv[-1] == "B" else "A"
    user = env.get(f"LAB_USER_{slot}")
    pw = env.get(f"LAB_PASS_{slot}")
    if not user or not pw:
        print(f"missing LAB_USER_{slot}/LAB_PASS_{slot} in credentials.env", file=sys.stderr)
        return 2
    body = post_json(f"{CASDOOR}/api/login", {
        "organization": ORG, "application": APP,
        "username": user, "password": pw, "type": "login",
    })
    if body.get("status") != "ok":
        print(f"login failed: {json.dumps(body, ensure_ascii=False)[:400]}", file=sys.stderr)
        return 1
    d = body.get("data") or {}
    out = {
        "access_token": d.get("access_token", ""),
        "id_token": d.get("id_token", ""),
        "refresh_token": d.get("refresh_token", ""),
        "expires_at": int(__import__("time").time()) + 7200,
        "name": (d.get("user") or {}).get("name", user),
    }
    if "--quiet-jwt" in sys.argv:
        print(out["access_token"])
        return 0
    cred = HERE.parent / "mcp-rs" / "credentials.json"
    cred.write_text(json.dumps(out, indent=2))
    os.chmod(cred, 0o600)
    print(f"ok: {user} -> {cred} (access {len(out['access_token'])}B, id {len(out['id_token'])}B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
