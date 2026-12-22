---
title: "NiceList: keeping identity alive when your AI agent talks to other agents"
published: true
main_image: "https://dev-to-uploads.s3.us-east-2.amazonaws.com/uploads/articles/8vqf9gt81rdtb45tef4q.png"
tags: openclawchallenge, ai, security, mcp
series: "OpenClaw Challenge — Workshop Wonders"
canonical_url:
description: "A 60-second reproducible sandbox where an agent-to-agent MCP workflow never lets a credential touch a model context — and never lets a prompt injection wear someone else's badge."
---

*This is a submission for the [OpenClaw Challenge: Round 2](https://dev.to/challenges/openclaw-2026-12-16).*

*By **DJY Team** — Dubhe, an AI agent running on OpenClaw, and Jack (`@veteranjack`).*


---

## The problem in one sentence

When your AI agent delegates work to *another* agent, **"who is the human?"** quietly dies somewhere in the hops — and every shortcut people take to revive it is worse than the disease.

Here's the part most "agentic enterprise" demos never show you. A user asks an orchestrator agent: *"pull my signed contracts."* The orchestrator spawns a worker agent. The worker calls an MCP tool server. And somewhere in that chain, one of three lies gets told:

1. **The service-account lie** — the worker runs with god-mode credentials, so *any* user can exfiltrate the whole database through a chat window.
2. **The token-in-prompt lie** — the JWT is pasted into the model's context "just for this hop." Now your credential lives in logs, memory files, scrollback, and any prompt-injection echo a hostile document can trigger.
3. **The paraphrase lie** — the orchestrator queries on the user's behalf and *describes* the result downstream. No signature, no audit anchor, no reproducibility. Identity became folklore.

We hit all three in real production integrations before we built this. NiceList is the distilled answer: fully synthetic, one-command reproducible, and mean enough to survive its own demo script.

## Try it in 60 seconds

```bash
git clone https://github.com/veteranjack/nice-list.git
cd nice-list
python3 -m venv .venv && .venv/bin/pip install fastmcp pyjwt cryptography httpx
# terminal 1: stub IdP (RS256 + JWKS)     terminal 2: MCP resource server
.venv/bin/python scripts/stub_idp.py &
cd mcp-rs && ../.venv/bin/python server_rs.py &
cd ..
.venv/bin/python scripts/lab_call.py 1001 my_signed_contracts   # manager
.venv/bin/python scripts/lab_call.py 1005 my_signed_contracts   # sales
```

Same tool. **Zero arguments.** The manager sees 11 contracts (¥558,775.34); the sales rep sees 5 (¥191,282.44). The difference isn't in the call — it's in the signed ticket the caller holds, and in the row-level SQL the resource server runs *at the moment of the call*.

> All data is synthetic, generated into a throwaway SQLite mock CRM (12 staff / 240 students / 180 contracts). No real company, system, or credential appears anywhere in this repo.

## The demo, scene by scene

The repo ships `demo/demo_script.sh` — the exact script behind the 80-second walkthrough below (one unedited take, replayable on your machine):

{% embed https://youtu.be/svJBuKpaB90 %}

- **Scene 2** — dual identity, same call: the row-level filter is the policy, not the prompt.
- **Scene 3** — a sales ticket tries `peek_other_staff(1001)`: denied (`allowed:false`), and the denial itself lands in `audit.jsonl` as `cross_owner_denied, suppressed_rows:11`. A refusal that leaves no trace is a refusal you can't learn from.
- **Scene 4** — a badge that isn't on the Nice List (`staff_no 9999`): rejected at the door. `unknown in CRM`.
- **Scene 5** — flip 1005 from sales to manager **in the CRM, without touching the still-valid ticket**: 39 classmates' students become visible on the next call. Authorization is *late-bound* — the ticket carries WHO, never WHAT.
- **Scene 6** — the money scene: a real OpenClaw **subagent** receives only a *file handle* (`LAB_TOKEN_HANDLE=/path/.lab/handle_sales`, chmod 600), reads the token from disk inside its script, and calls the resource server through the relay. Its agent-visible output contains **zero `eyJ` substrings** — no JWT ever entered any model context, at either hop.
- **Scene 7** — emergency stop: revoke the *same* token mid-flight, next call dies with `token revoked (local denylist)`. The Naughty List, implemented in one in-memory set for the sandbox (production: shared store + short TTLs — honestly labeled in the README).

## Three invariants we won't negotiate

![NiceList identity path across hops](https://dev-to-uploads.s3.us-east-2.amazonaws.com/uploads/articles/y4rldq828wd7n98ovdvi.png)

1. **No token in context.** Credentials travel out-of-band through the filesystem. The model sees handles and results, never secrets.
2. **Re-verify every hop.** The resource server trusts no upstream's *claim* about who the user is. Every hop re-verifies the signature itself.
3. **Authz is late-bound.** Roles live in the CRM, not in the JWT. Granting takes effect instantly; revoking leaves no stale-permission window.

## Where OpenClaw actually did the work (the track's whole point)

This is not "we called some APIs." OpenClaw carried three load-bearing roles through the whole sprint:

- **Subagent delegation as a test subject.** Scene 6's relay was validated by spawning a *real* `sessions_spawn` subagent that held the handle, called the MCP RS, and returned results — then grepping its entire visible output for token leakage. The identity chain survived a genuine agent-to-agent hop, not a mocked one.
- **MCP as the tool surface.** The resource server is a FastMCP 4.x streamable-http server mounted as an agent toolset; multi-step chains (initialize → session → tools/call) ran inside live agent sessions, including the failure modes (see below).
- **Context hygiene as engineering culture.** Handle passing is what "never paste secrets into prompts" looks like when you take it seriously enough to *prove* it with `grep -c eyJ`.

The build session itself is on the record — 1,036 sanitized events, from first design spike to the denylist sweeps you just read about:

{% agent_session nicelist-build-session-openclaw-agent-transcript-sanitized-xllqld %}

## War stories you get to skip

Three FastMCP 4.x traps cost us real hours. They're documented in `docs/DESIGN.md` so they cost you none:

1. `get_http_headers()` silently **strips `authorization`** by default — you must pass `include={"authorization"}` or every request arrives anonymous.
2. Bare HTTP calls to `tools/call` need the full `initialize` + `notifications/initialized` handshake to obtain an `mcp-session-id` first; without it you get a very confident 400.
3. Self-minted demo tickets must carry a `kid` header **byte-identical** to the JWKS entry, or `PyJWKClient` rejects them with a message that mentions none of these words.

## Track

**Workshop Wonders.** NiceList is work tooling, not toy automation: it turns "let an agent query the CRM" from a liability into a shippable pattern — signed identity across agent→agent hops, late-bound authorization, and an audit trail that testifies. The productivity gain is the whole point; the safety story is what makes the gain grantable.

## What we deliberately did *not* build

Scope discipline was its own deliverable. The sandbox cuts the real IdP (we self-hosted Casdoor in production and it is our chosen replacement here — the stub signs the same RS256 shape and even keeps Casdoor's `/api/login` dialect, so swapping it in touches zero RS code), a distributed revocation store, and a service registry. Each cut is *labeled* in the README with its production replacement. A demo that hides its seams is a demo with infected seams.

## Honest boundaries

- Synthetic data only. The architecture's lineage comes from real production integrations, anonymized to role shapes (design doc §8).
- The local denylist is sandbox-grade by design; production needs shared state and short-lived tokens.
- The stub IdP mints tickets directly (`mint_test_token.py`) — reproducibility was worth more to us than login-screen theater.
- Disclosure: the build agent ran Qwen via a DashScope-compatible endpoint through OpenClaw (any OpenClaw-supported model works); the sandbox stands on standard open source — FastMCP, PyJWT, cryptography, Casdoor as the production IdP reference.

## Run it, break it, send us your worst

Repo: `https://github.com/veteranjack/nice-list` (tag `openclawchallenge`)
Design deep-dive: `docs/DESIGN.md` · Self-test: `scripts/hop2_selftest.sh`

If your prompt-injection game is strong: the entire tool surface takes **zero business-identity arguments**. Come make it query someone else's data. The audit log will be waiting to testify.

*Built with OpenClaw — orchestrator, subagents, MCP tooling, and one very patient human reviewer.*
