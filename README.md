# NiceList — Identity That Survives the Agent→Agent Hop

*OpenClaw Challenge Round 2 · Track: Workshop Wonders · By **DJY Team** — Dubhe (an AI agent on OpenClaw), Jack (`@veteranjack`), and YY (chief morale officer, official hype human 🎉)*

> **The one-liner:** when one AI agent delegates work to another agent or a tool server, *who is the human?* — NiceList keeps that answer signed, scoped, revoked-on-demand, and audit-logged across every hop, **without a single credential ever entering a model context.**

> ⚠️ **Fully synthetic.** All data, staff numbers, services and ports in this repo are fabricated for the demo. No real company, person, or production system appears anywhere. The architecture was *inspired* by hard lessons from real integrations (credited in `docs/DESIGN.md` §8, redacted) and rebuilt from scratch during the challenge.

## Watch it work (80 seconds, no sound needed)

▶️ [`demo/nicelist.mp4`](demo/nicelist.mp4) — seven scenes: same API call, two identities, two truths; a prompt-injection attack that reads nothing; an escalation that flips an agent's power mid-session; a revocation that lands instantly; and a second agent hop that leaks zero JWT.

## Try it yourself (60 seconds)

```bash
git clone https://github.com/13240137000/nice-list.git
cd nice-list
python3 -m venv .venv && .venv/bin/pip install fastmcp pyjwt cryptography httpx
python3 mock-crm/seed.py                          # synthetic data: 12 staff / 240 students / 180 contracts
python3 scripts/gen_lab_keys.py                   # local demo keypair
.venv/bin/python scripts/stub_idp.py &            # terminal 1: stub IdP (60104, serves JWKS)
cd mcp-rs && ../.venv/bin/python server_rs.py &   # terminal 2: MCP resource server (60103)
cd ..
.venv/bin/python scripts/lab_call.py 1001 my_signed_contracts   # manager  → 11 contracts
.venv/bin/python scripts/lab_call.py 1005 my_signed_contracts   # sales    →  5 contracts
zsh demo/demo_script.sh                           # or run all seven scenes (asciinema records this)
```

No cloud account, no real IdP, no secrets to leak: the stub IdP self-signs RS256 tickets and the resource server verifies them against its JWKS — the same trust shape as production OIDC, in two local processes. The stub deliberately mirrors self-hosted **Casdoor** (open source — our production IdP of record): same ticket shape, same `/api/login` dialect, so pointing at a real Casdoor changes zero resource-server code.

## The three laws this sandbox enforces

1. **Identity is server-side.** MCP tools take *zero* business arguments. An injected prompt literally cannot express "query someone else" — the caller's staff number comes from the verified JWT, never from the model.
2. **Authorization is computed, not claimed.** The JWT carries only `sub/staff_no`. Roles and campus scope are looked up fresh at call time, so permission changes (up *and* down) take effect instantly, and revocation is a denylist hit away.
3. **Every denial leaves a scar.** Filtered and rejected requests append to `audit.jsonl` — metadata only, never business values — so you can *prove* who was refused when.

## Map

| Path | Role |
|---|---|
| `mock-crm/` | Synthetic CRM (SQLite: staff/student/contract) + data factory |
| `mcp-rs/` | FastMCP resource server: JWKS signature check, row-level scope, audit |
| `a2a-relay/` | Identity relay for the second hop (OpenClaw main → subagent via ACP) |
| `scripts/` | Ticket minting, demo orchestration, sanitizing helpers (`casdoor_login.py` speaks the real-IdP dialect for the swap-in path) |
| `docs/DESIGN.md` | Design decisions, the "Nice List" authorization model, redacted production lineage (§8) |
| `docs/devto_article.md` | The full write-up submitted to DEV |
| `docs/agent_session_digest.jsonl` | Sanitized OpenClaw agent-session records (submission artifact) |
| `demo/` | Seven-scene script + cast/gif/mp4 + cover/architecture images + generators |

## Why this is more than a mock

The security properties are *falsifiable in 60 seconds* (commands above), and the repo ships the receipts: the session digest is the actual agent transcript that built everything, the demo video is one unedited take of `demo/demo_script.sh`, and `grep -c eyJ` over scene-6 output is a challenge you can run yourself.

## Links

- Primary: <https://github.com/13240137000/nice-list> · Mirror (fast in mainland CN): <https://gitee.com/jackwangcn/nice-list>
- Submission tag: `openclawchallenge`
- 中文 README: [README.zh.md](README.zh.md)
