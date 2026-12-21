# NiceList — 智能体之间，身份不丢（OpenClaw Challenge Round 2 沙盒）

> 英文主 README 见 [README.md](README.md)，本文为中文留档版。

> **DJY Team**: Dubhe 天枢 (architecture & code) · Jack Wang (product & prod-scar-tissue source) · YY (chief morale officer, official hype human 🎉)

> ⚠️ 全仓库为**合成数据与自建服务**，与任何真实企业系统无关。架构灵感来自生产实践（已致谢），代码赛内重写。

**一句话**：当 agent 把工作转交给另一个 agent / 工具服务器时，"你是谁、你能看什么"如何**不丢、不滥、可审计**。

## 组件地图

| 目录 | 角色 | 端口 |
|---|---|---|
| `mock-crm/` | SQLite 假 CRM（staff/student/contract）+ 数据工厂 | — |
| `mcp-rs/` | FastMCP 资源服务器：JWKS 离线验签（RS256，桩 IdP）+ 行级权限 + 审计 | 60103 |
| `a2a-relay/` | 身份接力：OpenClaw main → service-core（ACP），token 随任务透传，第二跳重验 | — |
| `scripts/` | 取票、demo 编排、脱敏辅助脚本 | — |
| `docs/` | 设计决策（Nice List 授权模型、§8 生产血统脱敏）+ DEV 稿 + 会话 digest | — |
| `demo/` | 七幕演示剧本 + 录屏源件(cast/gif/mp4) + 封面/架构图 + 生成脚本 | — |

## 三条安全铁律

1. **身份服务端锚定** — MCP 工具零业务入参，LLM 怎么被注入都传不进"查别人"
2. **授权现算不发票** — JWT 只含 `sub/staff_no`；角色/校区边界由 RS 侧现查现算，改权限零等待
3. **越权必留痕** — 每一次被过滤/拒绝的请求落 `audit.jsonl`（只有元数据，无业务值）

## 快速开始

```bash
python3 -m venv .venv && .venv/bin/pip install fastmcp pyjwt cryptography httpx
python3 mock-crm/seed.py                        # 造合成数据
python3 scripts/gen_lab_keys.py                 # 生成本地演示密钥对
.venv/bin/python scripts/stub_idp.py &          # 终端1: 桩 IdP (60104, JWKS)
cd mcp-rs && ../.venv/bin/python server_rs.py & # 终端2: MCP RS (60103)
cd ..
.venv/bin/python scripts/lab_call.py 1001 my_signed_contracts   # 经理: 11 份
.venv/bin/python scripts/lab_call.py 1005 my_signed_contracts   # 销售: 5 份
zsh demo/demo_script.sh                          # 或完整七幕演示(asciinema 录这个)
```

## 链接

- 主仓：https://github.com/13240137000/nice-list · 国内镜像：https://gitee.com/jackwangcn/nice-list
- 提交 tag：`openclawchallenge`
