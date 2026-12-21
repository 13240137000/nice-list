#!/usr/bin/env python3
"""Sanitize the trajectory export into a publishable NiceList session digest.

Takes the NiceList build window from the redacted export, keeps
user/assistant/tool events, scrubs denylist patterns, truncates payloads.
Outputs docs/agent_session_digest.jsonl. Exits non-zero on residual leaks.

Structural patterns live below; organization-specific secrets live in
demo/denylist.txt (local-only, gitignored) so this script itself is
safe to publish.
"""
import json
import re
import sys
from pathlib import Path

SRC = Path('.openclaw/trajectory-exports/nicelist-r2/events.jsonl')
OUT = Path('docs/agent_session_digest.jsonl')
DENY_FILE = Path(__file__).resolve().parent / 'denylist.txt'
SINCE = '2026-12-18T05:00:00'  # UTC ~= first NiceList request (12.18 13:00 CST)

DENY = [
    (re.compile(r'eyJ[A-Za-z0-9_\-]{10,}'), '[JWT]'),
    (re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----'), '[PRIVATE-KEY-BEGIN]'),
    (re.compile(r'PGPASSWORD=\S+'), 'PGPASSWORD=[REDACTED]'),
    (re.compile(r'ou_[0-9a-f]{32}'), '[USER-ID]'),
]
if DENY_FILE.exists():
    for ln in DENY_FILE.read_text().splitlines():
        ln = ln.strip()
        if not ln or ln.startswith('#'):
            continue
        if '|||' in ln:
            pat, rep = ln.split('|||', 1)
        else:
            pat, rep = ln.rsplit('|', 1)  # replacement is always the last |-field
        DENY.append((re.compile(pat, re.I), rep))
    print(f'loaded {len(DENY)} deny patterns', file=sys.stderr)
else:
    print('warning: denylist.txt absent - org-specific patterns skipped', file=sys.stderr)

MAX_TEXT = 1500
DROP_TYPES = {'session.compaction', 'session.reset', 'session.model_change',
              'session.thinking_level_change', 'session.custom', 'session.custom_message'}


def scrub(s: str) -> str:
    for pat, rep in DENY:
        s = pat.sub(rep, s)
    return s


def clip(s: str) -> str:
    return s if len(s) <= MAX_TEXT else s[:MAX_TEXT] + f'…[+{len(s)-MAX_TEXT} chars]'


def texts_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for p in content:
            if isinstance(p, dict):
                if p.get('type') in ('text', 'tool_result_text'):
                    parts.append(p.get('text', ''))
                elif p.get('type') == 'tool_use':
                    parts.append(f"[tool_use {p.get('name')} {json.dumps(p.get('input', {}), ensure_ascii=False)[:400]}]")
            elif isinstance(p, str):
                parts.append(p)
        return '\n'.join(parts)
    return json.dumps(content, ensure_ascii=False)


def main() -> int:
    kept = dropped = 0
    with SRC.open() as f, OUT.open('w') as o:
        o.write(json.dumps({
            "type": "export.note",
            "note": "Sanitized digest of the OpenClaw build session for NiceList "
                    "(session 0ecc26ff, window 2026-12-18 13:00 CST .. 12.19). Denylist patterns replaced, "
                    "payloads truncated, non-message events dropped. The raw export (101MB) is "
                    "withheld because this long-lived session also contains unrelated personal "
                    "infrastructure context; this digest keeps only the NiceList build."
        }, ensure_ascii=False) + '\n')
        for line in f:
            e = json.loads(line)
            ts = e.get('ts', '')
            t = e.get('type', '')
            if ts < SINCE or t in DROP_TYPES:
                dropped += 1
                continue
            d = e.get('data', {})
            msg = d.get('message', d)
            rec = {'ts': ts, 'seq': e.get('seq'), 'type': t}
            if t in ('user.message', 'assistant.message'):
                rec['role'] = msg.get('role', t.split('.')[0])
                rec['text'] = clip(scrub(texts_of(msg.get('content'))))
            elif t == 'tool.call':
                rec['tool'] = msg.get('name') or d.get('name') or '?'
                rec['input'] = clip(scrub(json.dumps(msg.get('input') or d.get('arguments') or d, ensure_ascii=False)[:800]))
            elif t == 'tool.result':
                rec['result'] = clip(scrub(texts_of(msg.get('content') or d.get('content') or d))[:800])
            else:
                continue
            if not any(v for k, v in rec.items() if k not in ('ts', 'seq', 'type', 'role')):
                dropped += 1
                continue
            o.write(json.dumps(rec, ensure_ascii=False) + '\n')
            kept += 1
    text = OUT.read_text()
    hits = {p.pattern: len(p.findall(text)) for p, _ in DENY if p.search(text)}
    print(f'kept {kept}, dropped {dropped}, size {len(text)//1024}KB')
    print('residual:', hits if hits else 'CLEAN')
    if len(DENY) < 20:
        print('ERROR: too few deny patterns loaded - denylist parse suspect', file=sys.stderr)
        return 1
    return 0 if not hits else 1


if __name__ == '__main__':
    sys.exit(main())
