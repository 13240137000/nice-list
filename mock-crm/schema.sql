-- Mock CRM: 完全合成数据，与任何真实企业无关
-- 表结构刻意仿形常见 CRM 的对象关系（员工/学生/合同），但字段与数值全为假。
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS staff (
  staff_no   TEXT PRIMARY KEY,      -- 工号（身份锚点，进入 JWT sub）
  name       TEXT NOT NULL,
  role       TEXT NOT NULL DEFAULT 'sales',
  campus     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS student (
  id         INTEGER PRIMARY KEY,
  name       TEXT NOT NULL,          -- 全部假名
  owner_no   TEXT NOT NULL REFERENCES staff(staff_no),
  stage      TEXT NOT NULL,          -- 生命状态: 正常/已归档
  campus     TEXT NOT NULL,
  enrolled   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS contract (
  id         INTEGER PRIMARY KEY,
  code       TEXT NOT NULL UNIQUE,   -- MOCKHT-YYYYMMDD-NNNNN
  student_id INTEGER NOT NULL REFERENCES student(id),
  owner_no   TEXT NOT NULL REFERENCES staff(staff_no),
  amount     REAL NOT NULL,
  status     TEXT NOT NULL,          -- 签约完成/流程中/作废
  kind       TEXT NOT NULL,          -- 主合同/补充协议
  signed_at  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_student_owner ON student(owner_no);
CREATE INDEX IF NOT EXISTS idx_contract_owner ON contract(owner_no);
