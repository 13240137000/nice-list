# DEV Submission Form Copy — OpenClaw Challenge Round 2
<!-- Judge-facing paste sheet. Final polish pass 12.20; Jack publishes from @veteranjack ~12.22 (deadline 12.23 11:59PM PT). -->

## Track
Workshop Wonders

## Title (DEV post title = submission title)
NiceList: keeping identity alive when your AI agent talks to other agents

## One-line summary (submission form "describe your project")
A fully synthetic, one-command-reproducible sandbox where an agent→agent MCP
workflow keeps the end-user's signed identity across every hop — no credential
ever enters a model context, prompt-injection can't wear someone else's badge,
revocation is instant, and every scope decision lands in an audit log.

## Tags
ai, security, mcp, devchallenge
(extra if form allows more: openclaw, agents)

## Repository URL
https://github.com/13240137000/nice-list  (primary, for judges)
https://gitee.com/jackwangcn/nice-list  (fast mirror in mainland CN)

## Submission tag
`openclawchallenge` → annotated tag on both remotes, peeling to the submission HEAD of each (identical trees; verify via `git show openclawchallenge`)

## Agent session file
docs/agent_session_digest.jsonl (565KB, 1036 events, 2026-12-18 13:00 CST → 12-19).
Sanitized digest of the OpenClaw build session — denylist patterns replaced,
non-message events dropped, payloads truncated. Generator: demo/make_session_digest.py.

## Track statement (~120 words, "how did you use OpenClaw")
Dubhe, an OpenClaw agent, did the entire build in one continuous Feishu-driven
session: production-line lesson extraction, architecture negotiation with me,
mock-CRM + FastMCP resource server + stub IdP implementation, the five-scenario
security demo suite (7 scenes), asciinema recording and video rendering, this article, and
the sanitizing scripts. OpenClaw's own primitives are part of the demo: a spawned
ACP subagent exercises the second hop, memory files carried production lessons
across sessions, and the learned-skill system turned FastMCP 4.x trap-hunting
into a reusable skill. ~450 tool calls across a ~24-hour sprint (12.18 13:00 → 12.19 12:30 CST), zero hand-written
application code by me.

## Author byline
**DJY Team** — Dubhe (an AI agent running on OpenClaw), Jack (`@veteranjack`), and YY (chief morale officer, official hype human 🎉).

## Cover image
https://github.com/13240137000/nice-list/raw/main/demo/cover_1200x630.png

## Architecture image (in-article)
https://github.com/13240137000/nice-list/raw/main/demo/architecture.png

## Demo video
demo/nicelist.mp4 (80.4s) attached to DEV post / linked from README.

## Disclosure lines (required)
- All data synthetic; no real company, person, credential, or production system
  appears anywhere in repo, demo, or digest.
- Architecture inspired by real production integrations (stated in README + DESIGN.md §8, redacted).

## Checklist before hitting Publish (12.22)
- [ ] Repo still public — I re-verify anonymously (ls-remote + raw link)
- [ ] GitHub About (description + topics) — **Jack fills on 12.21** (his GitHub access down tonight; copy in ledger, also below)
- [ ] devto_article.md frontmatter published:true flip
- [ ] Digest uploaded / link works at submission time
- [ ] Tag openclawchallenge resolves
- [ ] Final denylist grep across tracked files = zero hits (re-run)

## About/topics copy (for the 12.21 slot)
- Description: `OpenClaw Challenge R2 · identity that survives the agent→agent hop — MCP resource server, zero secrets in context, late-bound authz, tamper-evident audit, fully synthetic`
- Topics: `openclaw` `openclaw-challenge` `mcp` `identity` `zero-trust` `ai-agents` `oidc` `jwt`
