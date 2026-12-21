# NiceList 设计总结（中文版存档）

> 英文主文档见 [DESIGN.md](DESIGN.md)（面向评审），本文为中文留档，内容同步至 2026-12-19。
> DJY Team · 2026-12-18 · 状态：核心已实现并全绿，本文与 HEAD 同步
> 一句话：多 agent 协作时，"你是谁、你能看什么"如何**不丢、不滥、可审计**。

## 1. 问题陈述

企业级 agent 工作流不再是单兵：用户请求进入**编排 agent**（OpenClaw main），
main 把子任务派给**执行 agent**（subagent / ACP peer），执行 agent 再调工具服务器（MCP RS）。
经典断链发生在第二跳之后：

```
用户 → main ──"查我名下合同"──▶ core → MCP RS
                ❌ "我"是谁，在传递中丢失
```

三种常见歪解及其代价：

| 歪解 | 后果 |
|---|---|
| ① core 用服务账号权限干活 | 权限暴涨：任何用户借 agent 之手看到全库 |
| ② 把 token 原文塞进 prompt 透传 | 凭证进入模型上下文 = 泄露面（日志/记忆/回显处处漏） |
| ③ main 代查后用自然语言转述 | 无审计锚点，结果不可复现，身份链断裂 |

## 2. 核心设计：三条不变量

```
IdP (Casdoor/桩)──RS256票──▶ main        票存 600 权限文件；跨进程只传句柄路径
                             │ env LAB_TOKEN_HANDLE=<path>
                             ▼
                           core          LLM 只见工具结果，永不接触票文
                             │ relay_call.py: 句柄→票→Bearer
                             ▼
                           MCP RS        JWKS 离线验签 → sub → CRM 现算行级过滤
                             ▼
                           audit.jsonl   每次调用落 sub/action/scope/n（无业务值）
```

1. **No token in context** — 凭据走文件系统带外通道（句柄=600 权限路径），模型上下文里只有句柄和结果
2. **Re-verify every hop** — RS 不信任任何"上游说他是谁"，只信签名票本身；每一跳都重新验签、重新查权限
3. **Authz is late-bound** — 票里只有身份（`sub`/`staff_no`），**没有权限快照**；角色/边界由 RS 现查 CRM，改权限零等待、撤权限零窗口

## 3. "Nice List" 授权模型（名字的双关）

整套权限裁决就是**名单制**：

- 身份名单：CRM `staff` 表查得到工号才放行，否则 `staff_no unknown in CRM`
- 行级名单：`WHERE owner = :me` —— 你名下的才给你；经理加一层校区名单
- 黑名单急停：`jti` 本地 denylist，`revoke_my_token` 一键把票移入 Naughty List
- 审计小本本：每次被过滤/拒绝都记 `audit.jsonl`（Santa 记 naughty kids 的同构物）

## 4. 组件与决策记录

| 组件 | 选型 | 为什么 |
|---|---|---|
| IdP | 离线桩（RS256 + JWKS）；可换真 Casdoor | 比赛沙盒要求零真实凭据；桩与真 IdP 的验签代码同构（都是 `PyJWKClient` 拉 JWKS），换源零改动 |
| 资源服务器 | FastMCP 4.x streamable-http | MCP 是 agent 工具接入的事实标准；`@mcp.tool` 即注册，auth 中间件可插 |
| 身份载体 | JWT header 带 `kid`，claims 带 `sub`/`staff_no` | 无状态验签；`kid` 为密钥轮换留门 |
| 业务库 | SQLite mock CRM（合成数据 12/240/180） | 单文件可复现；行级策略 SQL 即文档 |
| 撤销 | 本地 `jti` denylist | 生产应换 Redis/短票+RT；沙盒演示语义等价，README 已注明差异 |
| 跨 agent | 句柄透传（`LAB_TOKEN_HANDLE`） | 即 §2 不变量① 的落地；比 A2A 头透传更严苛——票不进任何模型上下文 |

### FastMCP 4.x 实操三坑（踩平记录）

1. `get_http_headers()` 默认剥 `authorization` —— 必须 `include={"authorization"}`
2. 裸 HTTP 调 `tools/call` 要先走 `initialize` + `notifications/initialized` 拿 `mcp-session-id`
3. 自签演示票的 header 必须带 `kid` 且与 JWKS 里的 key id 逐字一致，否则 `PyJWKClientError`

## 5. 工具面设计（防注入的接口形状)

| 工具 | 入参 | 说明 |
|---|---|---|
| `whoami` | 无 | 回显服务端解析身份 + `authz: live-evaluated` |
| `my_signed_contracts` | 无 | "我"由票定，LLM 无从伪造 |
| `my_students` | 可选过滤器 | 行级过滤先行，过滤器只在可见集内生效 |
| `peek_other_staff` | `staff_no` | **故意留的越权靶子**：演示拒绝+留痕路径 |
| `revoke_my_token` | 无 | 急停：当前 `jti` 入 denylist |

**关键形状**：只读工具零业务身份入参 —— prompt injection 无论如何诱导，都拼不出"查别人"的调用。

## 6. 验证矩阵（全部实测通过）

| # | 演示 | 现象 | 证明 |
|---|---|---|---|
| 1 | 双工号同调用 | 1001→11 份合同/¥558,775.34；1005→5 份/¥191,282.44 | 身份锚定 + 行级过滤 |
| 2 | 越权靶子 | sales 调 `peek_other_staff(1001)` → `allowed:false`，审计记 `cross_owner_denied, suppressed_rows:11` | 拒绝可观测 |
| 3 | 假身份 | `staff_no 9999` → `unknown in CRM` | 名单制兜底 |
| 4 | 急停 | revoke 后同票 `whoami` → `token revoked (local denylist)` | 撤销秒生效 |
| 5 | 权限反转 | 1005 升 manager（票不动）→ 审计 `scope: own→campus`，返回集现他人学员 | late-bound authz |
| 6 | 第二跳接力 | 真 subagent 持句柄跑全套：结果正确、输出零 `eyJ`（票文）| 句柄透传不降权不泄票 |

复现：见 README 快速开始 + `scripts/hop2_selftest.sh`。

## 7. 边界与诚实声明

- **沙盒**：全部合成数据，与任何真实企业系统无关；架构灵感来自生产实践（已致谢）
- **denylist 是本地文件**：生产环境需要共享存储 + 票 TTL 收紧；演示语义等价，工程差异如实标注
- **桩 IdP 无登录 UI**：`mint_test_token.py` 直签，为可复现性牺牲真实感——真 Casdoor 线已设计好替换点（同验签代码路径）

## 8. 系统集成谱系（本沙盒的生产血统，已脱敏）

NiceList 不是凭空写的玩具——它是团队过去数月在真实企业环境里设计、落地、踩坑验证过的**四套集成架构**的最小可复现合成版。以下只保留角色形状，隐去全部真实主体/域名/IP/凭据（赛题要求 synthetic，隐私红线也要求）：

### 线 1：企微级 IM → 自建桥 AS → SaaS IdP → MCP RS（身份翻译链）

```
企业 IM 客户端 ──OAuth2.1+PKCE──▶ 桥 AS ──方言适配──▶ SaaS IdP(发 opaque 票)
                                        │ 拿 opaque 票→查身份映射表→自签 RS256 JWT
                                        ▼
                                     MCP RS（JWKS 离线验签 + 行级权限）
```

生产判决（全部实测得出，沙盒继承其结论）：
- SaaS 不发 id_token、JWKS 永久空、userinfo 假门 → **去桥直连 RS 死刑，桥永久留任**——这就是 NiceList 里 IdP 桩必须存在的理由
- 客户端 `tools/call arguments` 恒为 `{}` → 印证了 §5 "零业务入参" 是唯一可行接口形状
- 票内只放身份（sub），权限现查——late-bound 原则的生产出处
- refresh 行为两家 SaaS 同词不同义（轮转 vs 非轮转）→ 跨系统词汇必须先实测再设计

### 线 2：自建 IdP 终审（Casdoor 位）

生产选型实测过的三条候选：两家主流企业 IM 平台（只是身份值，不发可验证凭证 → 否）、云 IDaaS（价格出局）、**自建 Casdoor（定稿）**。验证面：discovery/JWKS、RS256、自定义 properties 直通票内、aud 跨应用拦截、篡改一位即拒。NiceList 的 `stub_idp.py` 就是这套验签语义的离线影子：**接口同构，换真 IdP 零改 RS 代码**（待办中的 Casdoor 真连即证此点）。

### 线 3：A2A 点对点（agent ↔ agent 公网互联）

生产落地形态：反代白名单（只放 card + 任务端点）+ pairwise bearer token + peer×contextId 独立会话隔离。踩过的坑直接写进 NiceList 设计习惯：环境变量占位符在热重载后展开失效→密钥直接落磁盘 600 权限文件（同句柄哲学）；静态名片与插件默认卡双轨维护成本。

### 线 4：A2A Registry（Nacos 试验田）

发现→反查端点→实调全链路跑通，但注册格式版本与公网卡格式不一致需双轨同步——结论：**注册中心只在 peer 数量多到 pairwise 管不住时才值得引入**。NiceList 沙盒刻意不拉 Nacos 进主干，只在博文中作为演进路线提及。

### 五者归一

| 生产线的痛 | NiceList 沙盒里的对应演示 |
|---|---|
| 桥不可省（opaque 票无验签路） | IdP 桩 + JWKS 离线验签 |
| 票内零权限、身份白名单 | 权限反转演示（scope own→campus） |
| 行级过滤键映射 | mock CRM `owner_no` 即名单 |
| 密钥不进模型上下文 | 句柄透传 + 子代理实测零 `eyJ` |
| A2A peer 鉴权漂移 | jti 急停 + 审计可观测 |

> 一句话：生产里每一章判决书，在这里都变成一个可一键复现的 demo。这就是"架构灵感来自生产实践（已致谢）"那行的完整含义。

## 9. 与 OpenClaw 的关系（评题眼）

这不是"调用几个 API"的 demo，OpenClaw 在架构里承担三块**不可替代**的能力面：
1. **工具/状态编排** —— RS 作为 MCP server 挂进 agent 工具面，会话内多步链式调用
2. **子代理委派** —— 第二跳用真 `sessions_spawn` 子代理跑接力，身份链跨 agent 存活
3. **上下文卫生** —— 句柄透传模式正是"模型上下文里永远不出现密钥"这一 agent 安全实践的极端化展示
