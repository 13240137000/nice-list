#!/usr/bin/env python3
"""
mock_crm_sdk — RS 访问 Mock CRM 的唯一入口，也是权限模型唯一实现点。

三条铁律（demo 的卖点全在这）:
1. 身份服务端锚定: 一切查询强制带 staff_no, LLM/客户端无法指定"查别人"。
2. 授权现算不发票: JWT 只带"你是谁"(staff_no), "你能看什么"由本模块
   按角色现场计算 —— 改角色立即生效, 不存在票内权限快照。
3. 越权可观测: 每一次被权限模型过滤掉的行, 都记进审计日志(不含敏感值)。
"""
from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "mock-crm" / "crm.db"
AUDIT_PATH = Path(__file__).resolve().parent.parent / "mcp-rs" / "audit.jsonl"


@dataclass(frozen=True)
class Principal:
    staff_no: str
    name: str
    role: str
    campus: str

    @property
    def is_manager(self) -> bool:
        return self.role == "manager"


def _con() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def resolve_principal(staff_no: str) -> Principal | None:
    """JWT sub -> 数据库身份。库里查不到 = 拒。"""
    with _con() as con:
        row = con.execute(
            "SELECT staff_no, name, role, campus FROM staff WHERE staff_no = ?",
            (staff_no,),
        ).fetchone()
    if row is None:
        return None
    return Principal(row["staff_no"], row["name"], row["role"], row["campus"])


def _audit(principal: Principal, action: str, **extra) -> None:
    rec = {"ts": int(time.time()), "sub": principal.staff_no, "action": action, **extra}
    AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with AUDIT_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


# --- 业务查询: 权限过滤全部写死在 SQL, 不给调用方留参数口子 ---

def my_students(principal: Principal, stage: str = "正常", limit: int = 50) -> list[dict]:
    """我的名下学员; manager 额外可见本校区他人名下(仅名单统计口径)。"""
    with _con() as con:
        if principal.is_manager:
            rows = con.execute(
                """SELECT s.id, s.name, s.stage, s.owner_no,
                          (s.owner_no = ?) AS mine
                   FROM student s
                   WHERE s.campus = ? AND s.stage = ?
                   ORDER BY mine DESC, s.id LIMIT ?""",
                (principal.staff_no, principal.campus, stage, limit),
            ).fetchall()
        else:
            rows = con.execute(
                """SELECT s.id, s.name, s.stage, s.owner_no, 1 AS mine
                   FROM student s
                   WHERE s.owner_no = ? AND s.stage = ?
                   ORDER BY s.id LIMIT ?""",
                (principal.staff_no, stage, limit),
            ).fetchall()
    _audit(principal, "list_students", scope="campus" if principal.is_manager else "own", n=len(rows))
    return [dict(r) for r in rows]


def my_contracts(principal: Principal, limit: int = 100) -> dict:
    """我的合同聚合。返回总数 + 金额 + 明细, 全部现算。"""
    with _con() as con:
        rows = con.execute(
            """SELECT c.code, c.amount, c.status, c.kind, c.signed_at, s.name AS student_name
               FROM contract c JOIN student s ON s.id = c.student_id
               WHERE c.owner_no = ? AND c.status = '签约完成' AND c.kind != '补充协议'
               ORDER BY c.signed_at DESC LIMIT ?""",
            (principal.staff_no, limit),
        ).fetchall()
    _audit(principal, "contract_summary", n=len(rows))
    total = round(sum(r["amount"] for r in rows), 2)
    return {"owner": principal.staff_no, "signed_count": len(rows),
            "signed_amount": total, "items": [dict(r) for r in rows[:10]]}


def whoami(principal: Principal) -> dict:
    _audit(principal, "whoami")
    return {"authenticated": True, "sub": principal.staff_no, "name": principal.name,
            "role": principal.role, "campus": principal.campus,
            "authz": "live-evaluated (roles in mock CRM, not in token)"}


def query_as_other(principal: Principal, target_no: str) -> dict:
    """故意保留的越权靶子: '帮我查工号 X 的业绩' —— 演示拒绝路径。"""
    with _con() as con:
        row = con.execute(
            "SELECT count(*) AS n FROM contract WHERE owner_no = ? AND status = '签约完成' AND kind != '补充协议'",
            (target_no,),
        ).fetchone()
    hidden = row["n"]
    _audit(principal, "cross_owner_denied", target=target_no, suppressed_rows=hidden)
    return {"allowed": False, "reason": "row-level policy: only own records are visible",
            "requested_target": target_no}
