# 身份接力设计（Identity Relay）— 中文版存档

> 英文主文档见 [DESIGN.md](DESIGN.md)（面向评审），本文为中文留档，内容同步至 2026-12-19。

## 问题

企业里一个 agent 不再是单兵：用户的请求进 **编排 agent**（OpenClaw main），
它把子任务派给 **执行 agent**（service-core / 其他 peer）。经典断链：

```
用户 → main ──"帮我查我名下合同"──▶ core → MCP RS
                 ❌ "我"是谁在第二跳丢了
常见歪解: ① core 用服务账号权限 → 越权 (权限暴涨)
          ② 把 token 原文塞进 prompt → 凭证进模型上下文 (泄露面)
          ③ main 代查后口述结果 → 无审计锚点
```

## 本 lab 的答案：句柄透传 + 逐跳重验 + 权限现算

```
Casdoor (IdP)──RS256票──▶ main          (票存 600 权限文件, 环境只传句柄路径)
                            │ ACP spawn: env LAB_TOKEN_HANDLE=~/.lab_token
                            ▼
                          core           (LLM 只见工具结果, 永不接触票文)
                            │ relay_call.py 句柄→票→Bearer
                            ▼
                          MCP RS         (JWKS 离线验签 → sub → mock CRM 行级过滤)
                            ▼
                          audit.jsonl    (每次调用: sub/action/scope/n)
```

三条不变量：
1. **No token in context** — 跨 agent 传句柄（路径），凭证本体走文件系统带外通道
2. **Re-verify every hop** — RS 不信任任何"上游说他是谁"，只信签名票
3. **Authz is late-bound** — 角色改在 CRM，下一跳立即生效；票里永无权限快照

## 现场演示的三个反转

| 演示 | 现象 | 证明 |
|---|---|---|
| 双工号同调用 | `my_signed_contracts` 零参数，manager/sales 各得各的数 | 身份锚定+行级过滤 |
| 越权靶子 | sales 调 `peek_other_staff` → allowed:false + 审计留痕 | 拒绝可观测 |
| 权限反转 | 把 sales01 升为 manager 再调 `my_students` → 结果集当场扩大（票未换） | 授权现算 |
| 急停 | `revoke_my_token` 后同票再调 → 被拒 | 撤销阶梯 |
