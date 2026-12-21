# NiceList — Design Summary

> DJY Team · 2026-12-18 (rev. 12-19) · Status: core implemented, all green; this doc tracks HEAD. 中文版存档：[DESIGN.zh.md](DESIGN.zh.md)
> One-liner: when agents collaborate, "who are you and what may you see" must survive **without loss, without abuse, with an audit trail**.

## 1. Problem statement

Enterprise agent workflows are no longer single-player. A user request enters the **orchestrator agent** (OpenClaw main); main delegates sub-tasks to an **executor agent** (subagent / ACP peer); the executor calls the tool server (MCP RS). The classic break happens after the second hop:

```
user → main ──"pull my signed contracts"──▶ core → MCP RS
                ❌ "my" — whose? — lost in transit
```

Three common shortcuts and what they cost:

| Shortcut | Consequence |
|---|---|
| ① core works with a service account | Permission explosion: any user exfiltrates the whole DB through a chat window |
| ② paste the raw token into the prompt | Credential enters model context = leak surface (logs, memory files, scrollback, injection echoes) |
| ③ main queries and *paraphrases* downstream | No audit anchor, irreproducible results, identity chain becomes folklore |

## 2. Core design: three invariants

```
IdP (stub, RS256)──signed ticket──▶ main      ticket lives in a 600-perm file; cross-process only the handle path travels
                                     │ env LAB_TOKEN_HANDLE=<path>
                                     ▼
                                   core       LLM sees tool results only, never the ticket text
                                     │ relay_call.py: handle→ticket→Bearer
                                     ▼
                                   MCP RS     JWKS offline verify → sub → live row-level filter against CRM
                                     ▼
                                   audit.jsonl sub/action/scope/n per call (no business values)
```

1. **No token in context** — credentials travel out-of-band via the filesystem (handle = 600-perm path); the model context contains only handles and results.
2. **Re-verify every hop** — the RS trusts no upstream claim of "who he says he is", only the signed ticket itself; every hop re-verifies and re-queries permissions.
3. **Authz is late-bound** — the ticket carries identity only (`sub`/`staff_no`), **no permission snapshot**; roles and campus boundaries are looked up fresh at call time: permission changes take effect instantly, revocation has zero window.

## 3. The "Nice List" authorization model (the pun is the design)

Every decision is list-based:

- **Identity list**: a staff number must exist in the CRM `staff` table, else `staff_no unknown in CRM`
- **Row list**: `WHERE owner = :me` — what's yours is yours; managers add one campus-list layer
- **Naughty list (kill switch)**: local `jti` denylist; `revoke_my_token` moves your ticket onto it in one call
- **Little red book**: every filtered/denied request is recorded in `audit.jsonl` (metadata only, never business values) — Santa keeps notes on naughty kids

## 4. Components & decision record

| Component | Choice | Why |
|---|---|---|
| IdP | Offline stub (RS256 + JWKS); swappable for Casdoor or any OIDC-issuer | Sandbox rule: zero real credentials. Stub and real IdP verification are code-isomorphic (`PyJWKClient` pulling JWKS) — swapping sources changes nothing in the RS. The stub even keeps Casdoor's `/api/login` dialect (see `scripts/casdoor_login.py`) |
| Resource server | FastMCP 4.x streamable-http | MCP is the de-facto standard for agent tool access; `@mcp.tool` registers, auth middleware pluggable |
| Identity carrier | JWT with `kid` header, `sub`/`staff_no` claims | Stateless verification; `kid` leaves the door open for key rotation |
| Business DB | SQLite mock CRM (synthetic 12/240/180) | Single file, reproducible; the row-level policy SQL *is* the documentation |
| Revocation | Local `jti` denylist | Production would use shared storage + short TTL + refresh tokens; the demo semantics are equivalent and the difference is stated |
| Cross-agent | Handle passing (`LAB_TOKEN_HANDLE`) | Concrete form of invariant ①; stricter than A2A header passing — the ticket never enters any model context |

### FastMCP 4.x traps we bled on (documented so you don't)

1. `get_http_headers()` **strips `authorization` by default** — pass `include={"authorization"}` or every request arrives anonymous
2. Bare HTTP calls to `tools/call` require the full `initialize` + `notifications/initialized` handshake first to obtain an `mcp-session-id`; without it you get a very confident 400
3. Self-minted demo tickets must carry a `kid` header **byte-identical** to the JWKS entry, or `PyJWKClient` rejects them with a message mentioning none of these words

## 5. Tool-surface design (the injection-proof shape)

| Tool | Inputs | Notes |
|---|---|---|
| `whoami` | none | Echoes server-resolved identity + `authz: live-evaluated` |
| `my_signed_contracts` | none | "my" is decided by the ticket; the LLM cannot forge it |
| `my_students` | optional filters | Row-level filter runs first; filters only operate within the visible set |
| `peek_other_staff` | `staff_no` | **Deliberate attack target**: demonstrates deny + audit path |
| `revoke_my_token` | none | Kill switch: current `jti` onto the denylist |

**Key shape**: read-only tools take *zero* business identity arguments — no matter how a prompt injection steers the model, it cannot compose a "query someone else" call.

## 6. Verification matrix (all rows are live-tested)

| # | Demo | Observed | Proves |
|---|---|---|---|
| 1 | Two staff, same call | 1001→11 contracts/¥558,775.34; 1005→5/¥191,282.44 | Identity anchoring + row-level filtering |
| 2 | Attack target | sales calls `peek_other_staff(1001)` → `allowed:false`; audit logs `cross_owner_denied, suppressed_rows:11` | Denials are observable |
| 3 | Fake identity | `staff_no 9999` → `unknown in CRM` | List-based fallback |
| 4 | Kill switch | After revoke, same ticket `whoami` → `token revoked (local denylist)` | Revocation is instant |
| 5 | Privilege flip | 1005 promoted to manager (ticket unchanged) → audit `scope: own→campus`, result set gains classmates' students | Late-bound authz, up *and* down |
| 6 | Second hop | A real subagent holds the handle, runs the full suite: correct results, **zero `eyJ`** in output | Handle passing neither weakens nor leaks |

Reproduce: README quickstart + `scripts/hop2_selftest.sh`.

## 7. Boundaries & honesty

- **Sandbox**: fully synthetic data; no relation to any real company system. Architecture inspired by production practice (credited; see §8, redacted)
- **Denylist is a local file**: production needs shared storage + tighter ticket TTL; demo semantics equivalent, engineering gap stated
- **Stub IdP has no login UI**: `mint_test_token.py` self-signs for reproducibility — the Casdoor replacement point is designed (same verification code path, same login dialect)

## 8. System-integration lineage (production ancestry, redacted)

NiceList is not a toy written from thin air — it is the minimal reproducible synthetic edition of **four integration architectures** this team designed, shipped, and scar-tested in real enterprise environments over past months. Only role shapes are kept below; all real subjects, domains, IPs and credentials are redacted (the challenge requires synthetic data, and privacy requires it too):

### Line 1: enterprise IM → self-built bridge AS → SaaS IdP → MCP RS (identity translation chain)

Production verdicts (all measured, inherited by the sandbox):
- The SaaS IdP issues opaque tokens, its JWKS stays permanently empty, userinfo is a fake door → **the bridge is permanent**; this is exactly why NiceList ships an IdP that actually *verifies signatures* rather than trusting an upstream blob
- Client `tools/call arguments` were always `{}` → validated §5's zero-business-arg interface as the only viable shape
- Tickets carry identity only; permissions are live-queried — the production birth of late-bound authz
- Two SaaS vendors used the word "refresh" with opposite semantics (rotating vs non-rotating) → measure vocabulary before designing across systems

### Line 2: self-hosted IdP finalist

Shortlist actually measured: corporate IM platforms (identity *values* only, no verifiable credentials → rejected), cloud IDaaS (pricing out), **self-hosted open-source Casdoor (chosen)**. Verified surface with a live Casdoor: discovery/JWKS, RS256, custom properties flowing into tokens, cross-app `aud` rejection, one-bit tamper rejection. NiceList's `stub_idp.py` is the offline shadow of that verification semantics — same ticket shape, same login-API dialect — so **swapping in real Casdoor changes zero RS code.** (Casdoor is an open-source product; naming it is public fact, not disclosure.)

### Line 3: A2A point-to-point (agent ↔ agent over the public internet)

Production form: reverse-proxy allowlist (card + task endpoints only) + pairwise bearer tokens + per peer×contextId session isolation. Lessons folded straight into NiceList habits: env-var placeholders silently fail after hot reload → keys live on disk in 600-perm files (same handle philosophy); dual-track agent-card maintenance is a tax.

### Line 4: A2A registry experiment

Discovery → endpoint reverse-lookup → live call all worked end-to-end, but the registry's card format diverged from the public card format, forcing dual-track sync → conclusion: **a registry is only worth its complexity once pairwise management actually breaks down.** The NiceList sandbox deliberately keeps it out of the trunk, mentioning it only as an evolution path.

### Convergence

| Production scar | Sandbox demo |
|---|---|
| Bridge unavoidable (no verification path for opaque tokens) | IdP stub + JWKS offline verification |
| Zero permissions in ticket, identity allowlist | Privilege-flip demo (scope own→campus) |
| Row-level filter key mapping | mock CRM `owner_no` as the list |
| Keys never in model context | Handle passing + real subagent, zero `eyJ` |
| A2A peer-auth drift | `jti` kill switch + observable audit |

> In one line: every production verdict became a one-command reproducible demo here. That is the full meaning of "architecture inspired by production practice (credited)".

## 9. Why OpenClaw is load-bearing (the track question)

Not a "we called some APIs" demo — OpenClaw carries three irreplaceable capability surfaces:
1. **Tool/state orchestration** — the RS mounts into the agent toolset as an MCP server; multi-step chains run inside live agent sessions
2. **Subagent delegation** — the second hop is a *real* `sessions_spawn` subagent; the identity chain survives a genuine agent-to-agent hop
3. **Context hygiene** — handle passing is "never paste secrets into prompts" taken seriously enough to *prove* it with `grep -c eyJ`
