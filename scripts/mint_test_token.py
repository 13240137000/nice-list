#!/usr/bin/env python3
"""mint_test_token.py — 演示夹具：本地 RS 域私钥签 Casdoor 同型 JWT。
仅用于第二/第三测试身份的可复现演示（真实登录链走 Casdoor 密码流）。
私钥由 scripts/gen_lab_keys.py 生成, 与 Casdoor 测试组织 app 的 JWKS 对齐。
"""
import os
import sys
import time
from pathlib import Path

import jwt

KEYS = Path(__file__).resolve().parent / "lab_keys"


def main() -> int:
    staff = sys.argv[1] if len(sys.argv) > 1 else "1001"
    priv = (KEYS / "private.pem").read_text()
    now = int(time.time())
    payload = {
        "iss": os.environ.get("LAB_ISSUER", "http://127.0.0.1:60104"),
        "aud": "mock-crm-mcp",
        "sub": f"relay-lab_{staff}",
        "iat": now, "exp": now + 3600,
        "jti": f"demo-{staff}-{now}",
        "properties": {"staff_no": staff},
    }
    print(jwt.encode(payload, priv, algorithm="RS256", headers={"kid": "lab-key-1"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
