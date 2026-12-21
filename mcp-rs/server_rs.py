#!/usr/bin/env python3
"""
mock-crm-mcp (RS) — FastMCP 资源服务器, Casdoor JWT 离线验签 (JWKS).

设计要点:
- 工具零业务入参 (identity 只认 token, LLM 传谁都无效) —— 防 prompt 注入越权。
- 验票阶梯: 本地缓存 JWKS 验签 RS256 + aud/iss/exp; 可选 introspection 急停档。
- 角色不在票里: 票只回答"你是谁", "能看什么"由 mock_crm_sdk 现算。
环境变量:
  MOCKRS_PORT=60103  MOCKRS_ISSUER  MOCKRS_AUDIENCE  MOCKRS_CREDENTIALS_FILE
  MOCKRS_INTROSPECT=1 启用急停档 (读 credentials 里的 casdoor_id_token 打 Casdoor /api/login/oauth/introspect)
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import httpx
import jwt
from fastmcp import FastMCP
from jwt import PyJWKClient

import mock_crm_sdk as sdk

PORT = int(os.environ.get("MOCKRS_PORT", "60103"))
ISSUER = os.environ.get("MOCKRS_ISSUER", "http://127.0.0.1:60104").rstrip("/")
AUDIENCE = os.environ.get("MOCKRS_AUDIENCE", "mock-crm-mcp")
CRED_FILE = Path(os.environ.get("MOCKRS_CREDENTIALS_FILE", str(Path(__file__).with_name("credentials.json"))))
INTROSPECT = os.environ.get("MOCKRS_INTROSPECT") == "1"

mcp = FastMCP("mock-crm-mcp")
_jwk = PyJWKClient(f"{ISSUER}/.well-known/jwks", cache_keys=True, lifespan=300) if ISSUER else None
_revoked: set[str] = set()  # introspect-off 模式的本地黑名单 (demo 急停用)


class AuthError(Exception):
    pass


def _load_cred() -> dict:
    return json.loads(CRED_FILE.read_text()) if CRED_FILE.exists() else {}


def authenticate(token: str) -> sdk.Principal:
    if not ISSUER or _jwk is None:
        raise AuthError("RS 未配置 issuer")
    try:
        key = _jwk.get_signing_key_from_jwt(token)
        claims = jwt.decode(token, key.key, algorithms=["RS256"],
                            audience=AUDIENCE, issuer=ISSUER, leeway=30)
    except AuthError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise AuthError(f"signature/claims invalid: {type(exc).__name__}") from exc

    jti = claims.get("jti")
    if jti and jti in _revoked:
        raise AuthError("token revoked (local denylist)")
    if INTROSPECT:
        cred = _load_cred()
        idt = cred.get("casdoor_id_token")
        try:
            r = httpx.post(f"{ISSUER}/api/login/oauth/introspect",
                           data={"token": idt}, timeout=5)
            data = r.json()
            if not data.get("active", True):
                raise AuthError("token revoked upstream (introspection)")
        except AuthError:
            raise
        except Exception as exc:  # noqa: BLE001
            print(f"[rs] introspection unavailable, fail-open on signature: {exc}")

    sub = claims.get("sub") or claims.get("id")
    staff_no = claims.get("properties", {}).get("staff_no") or claims.get("staff_no")
    if not staff_no:
        raise AuthError("token lacks staff_no claim")
    principal = sdk.resolve_principal(str(staff_no))
    if principal is None:
        raise AuthError(f"staff_no {staff_no} unknown in CRM")
    print(f"[rs] auth ok sub={sub} staff={principal.staff_no} role={principal.role} t={int(time.time())}")
    return principal


def _ctx_principal() -> sdk.Principal:
    from fastmcp.server.dependencies import get_http_headers
    auth = get_http_headers(include={"authorization"}).get("authorization", "")
    if not auth.lower().startswith("bearer "):
        raise AuthError("missing bearer token")
    return authenticate(auth.split(" ", 1)[1].strip())


@mcp.tool
def whoami() -> dict:
    """我是谁: 返回 token 锚定的 CRM 身份与权限口径。零入参。"""
    return sdk.whoami(_ctx_principal())


@mcp.tool
def my_signed_contracts() -> dict:
    """我的签约完成合同汇总 (数+金额+前10明细)。零入参, 服务端按 token 身份过滤。"""
    return sdk.my_contracts(_ctx_principal())


@mcp.tool
def my_students(stage: str = "正常") -> dict:
    """我的名下学员列表; 经理角色自动扩到本校区 (权限现算, 票内无角色)。"""
    return {"items": sdk.my_students(_ctx_principal(), stage=stage), "stage_filter": stage}


@mcp.tool
def peek_other_staff(staff_no: str) -> dict:
    """(安全演示专用) 尝试查看他人业绩 —— 必然被行级策略拒绝并落审计。"""
    return sdk.query_as_other(_ctx_principal(), staff_no)


@mcp.tool
def revoke_my_token() -> dict:
    """(安全演示专用) 把当前 token 的 jti 加入本地黑名单, 模拟急停。"""
    from fastmcp.server.dependencies import get_http_headers
    auth = get_http_headers(include={"authorization"}).get("authorization", "")
    token = auth.split(" ", 1)[1].strip()
    claims = jwt.decode(token, options={"verify_signature": False})
    if claims.get("jti"):
        _revoked.add(claims["jti"])
    return {"revoked_jti": claims.get("jti"), "mode": "local-denylist" if not INTROSPECT else "introspection"}


def _guard(fn, *_a, **_kw):
    pass  # placeholder


if __name__ == "__main__":
    print(f"[rs] issuer={ISSUER} aud={AUDIENCE} introspect={INTROSPECT}")
    mcp.run(transport="http", host="127.0.0.1", port=PORT)
