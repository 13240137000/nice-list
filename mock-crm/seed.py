#!/usr/bin/env python3
"""生成完全合成的 CRM 数据（随机假名/假合同号）。幂等：重建库。"""
import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

DB = Path(__file__).with_name("crm.db")
SCHEMA = Path(__file__).with_name("schema.sql")

SURNAMES = "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨".replace(" ", "")
GIVEN = "伟芳娜敏静丽强磊军洋勇艳杰娟涛明超霞平刚桂英华玉萍红".replace(" ", "")
CAMPUSES = ["冰城校区", "沈城校区", "沪上校区", "鹏城校区"]
STAGES = ["正常", "正常", "正常", "正常", "已归档"]
STATUSES = ["签约完成", "签约完成", "签约完成", "流程中", "作废"]
KINDS = ["主合同", "主合同", "主合同", "主合同", "补充协议"]


def main() -> int:
    rng = random.Random(20261218)  # 固定种子 -> 可复现
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA.read_text(encoding="utf-8"))

    staff = []
    for i in range(12):
        no = str(1001 + i)
        staff.append((no, rng.choice(SURNAMES) + rng.choice(GIVEN) + rng.choice(GIVEN),
                      "manager" if i == 0 else "sales", rng.choice(CAMPUSES)))
    con.executemany("INSERT INTO staff VALUES (?,?,?,?)", staff)

    students = []
    for sid in range(1, 241):
        owner = rng.choice(staff)
        students.append((sid, rng.choice(SURNAMES) + rng.choice(GIVEN) + rng.choice(GIVEN),
                         owner[0], rng.choice(STAGES), owner[3], rng.random() < 0.6))
    con.executemany("INSERT INTO student VALUES (?,?,?,?,?,?)", students)

    contracts = []
    base = date(2025, 1, 6)
    for cid in range(1, 181):
        st = rng.choice(students)
        signed = base + timedelta(days=rng.randrange(0, 700))
        contracts.append((cid, f"MOCKHT-{signed:%Y%m%d}-{50000 + cid}", st[0], st[2],
                          round(rng.uniform(3000, 68000), 2), rng.choice(STATUSES),
                          rng.choice(KINDS), signed.isoformat()))
    con.executemany("INSERT INTO contract VALUES (?,?,?,?,?,?,?,?)", contracts)
    con.commit()
    n = con.execute("SELECT (SELECT count(*) FROM staff), (SELECT count(*) FROM student), (SELECT count(*) FROM contract)").fetchone()
    print(f"seeded staff={n[0]} student={n[1]} contract={n[2]} -> {DB}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
