# Identity Relay Design (the second hop)

> Chinese version archived: [DESIGN.zh.md](DESIGN.zh.md)

## Problem

In the enterprise, an agent is no longer a solo actor: a user's request enters the
**orchestrator agent** (OpenClaw main), which delegates sub-tasks to an
**executor agent** (service-core / other peers). The classic chain break:

```
user → main ──"pull my signed contracts"──▶ core → MCP RS
                 ❌ "my" — whose? — lost at hop 2
Common wrong turns: ① core runs on a service account → privilege explosion
                    ② raw token pasted into the prompt → credential enters model context
                    ③ main queries then paraphrases downstream → no audit anchor
```

## This lab's answer: handle passing + re-verify every hop + live-evaluated authz

```
IdP (stub, Casdoor-shaped)──RS256 ticket──▶ main    (ticket in a chmod-600 file; only the handle path crosses processes)
                            │ ACP spawn: env LAB_TOKEN_HANDLE=~/.lab_token
                            ▼
                          core                      (LLM sees tool results only, never ticket text)
                            │ relay_call.py: handle → ticket → Bearer
                            ▼
                          MCP RS                    (JWKS offline verify → sub → mock CRM row-level filter)
                            ▼
                          audit.jsonl               (per call: sub/action/scope/n)
```

Three invariants:
1. **No token in context** — across agents, pass a *handle* (a path); the credential itself travels out-of-band through the filesystem
2. **Re-verify every hop** — the RS trusts no upstream's claim of who the user is, only the signed ticket
3. **Authz is late-bound** — role changes land in the CRM and take effect on the next hop instantly; the ticket never carries a permission snapshot

## The reversals demonstrated live

| Demo | Observed | Proves |
|---|---|---|
| Two staff, same call | `my_signed_contracts` takes zero arguments; manager and sales each get their own rows | Identity anchoring + row-level filtering |
| Attack target | sales calling `peek_other_staff` → `allowed:false` + audit trail | Denials are observable |
| Privilege flip | Promote sales01 to manager, call `my_students` again → result set expands (same ticket) | Authorization is evaluated live |
| Emergency stop | After `revoke_my_token`, the same ticket is rejected | Instant revocation |

Reproduce end-to-end: repo README quickstart + `scripts/hop2_selftest.sh`.
