#!/usr/bin/env python3
"""
gen_lab_keys.py — 生成 lab RS256 密钥对 + 一个极简 JWKS 桩服务(60104)。

为什么有桩: submission 要能在评委机器上零依赖复现(离线/无 Casdoor 也能跑),
真环境则把 MOCKRS_ISSUER 指到 Casdoor —— 两者票型完全同构(RS256+aud/iss+jti+properties)。
"""
from __future__ import annotations

import json
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

KEYS = Path(__file__).resolve().parent / "lab_keys"


def gen() -> None:
    KEYS.mkdir(exist_ok=True)
    if (KEYS / "private.pem").exists():
        print("keys already present")
        return
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    (KEYS / "private.pem").write_bytes(k.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))
    pub = k.public_key().public_numbers()

    def b64(n: int, ln: int) -> str:
        import base64
        return base64.urlsafe_b64encode(n.to_bytes(ln, "big")).rstrip(b"=").decode()

    jwks = {"keys": [{"kty": "RSA", "kid": "lab-key-1", "use": "sig", "alg": "RS256",
                      "n": b64(pub.n, 256), "e": b64(pub.e, 3)}]}
    (KEYS / "jwks.json").write_text(json.dumps(jwks, indent=2))
    print(f"generated {KEYS}")


if __name__ == "__main__":
    gen()
