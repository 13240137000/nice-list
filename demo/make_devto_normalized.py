#!/usr/bin/env python3
"""Emit DEV agent-session *normalized* curated_data (server-side wire format).

DEV's browser parsers are the only path on the upload page; when they fail the
session saves with empty curated_data ("0 of 0 messages"). The API path
(POST /api/agent_sessions, curated_data param) accepts the normalized shape
directly, validated by NormalizedDataValidator:
  {messages: [{role: user|assistant, content: [{type: text|tool_call, ...}],
    index}], metadata: {...}}
This builds that JSON straight from the sanitized digest — no browser parser.

Usage: python3 demo/make_devto_normalized.py docs/agent_session_digest.jsonl docs/agent_session_devto_normalized.json
"""
import json
import re
import sys

HERE = __file__.rsplit("/", 1)[0]
DENYLIST = f"{HERE}/denylist.txt"


def load_patterns(path):
    pats = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.rsplit("|", 1)
            if len(parts) != 2:
                continue
            pat = parts[0].split("||")[0] if "||" in line else parts[0]
            if not pat:
                continue
            try:
                pats.append(re.compile(pat))
            except re.error:
                continue
    return pats


def main():
    src, dst = sys.argv[1], sys.argv[2]
    messages = []
    note = None
    start = end = None

    def push(role, blocks, ts):
        if not blocks:
            return
        messages.append({"role": role, "content": blocks, "index": len(messages)})
        nonlocal start, end
        if ts:
            start = start or ts
            end = ts

    for line in open(src, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        d = json.loads(line)
        t = d.get("type")
        ts = d.get("ts")
        if t == "export.note":
            note = d.get("note", "")
        elif t == "user.message":
            text = d.get("text", "")
            if note:
                text = f"[export note] {note}\n\n{text}"
                note = None
            push("user", [{"type": "text", "text": text}], ts)
        elif t == "assistant.message":
            push("assistant", [{"type": "text", "text": d.get("text", "")}], ts)
        elif t == "tool.call":
            try:
                inp = json.loads(d.get("input") or "{}")
            except json.JSONDecodeError:
                inp = {"raw": d.get("input", "")}
            block = {"type": "tool_call", "name": d.get("tool", "tool"), "input": inp}
            if ts:
                block["timestamp"] = ts
            push("assistant", [block], ts)
        elif t == "tool.result":
            for m in reversed(messages):
                b = m["content"][0]
                if m["role"] == "assistant" and b["type"] == "tool_call" and "output" not in b:
                    b["output"] = d.get("result", "")
                    break

    data = {
        "messages": messages,
        "metadata": {
            "tool_name": "claude_code",
            "total_messages": len(messages),
            "start_time": start,
            "end_time": end,
            "source_note": "OpenClaw build session (sanitized digest, re-encoded to this wire format for hosting)",
        },
    }
    blob = json.dumps(data, ensure_ascii=False)

    patterns = load_patterns(DENYLIST)
    hits = [p.pattern for p in patterns if p.search(blob)]
    if hits:
        print(f"FAIL denylist hits: {hits}", file=sys.stderr)
        sys.exit(1)
    if len(blob.encode()) > 10 * 1024 * 1024:
        print("FAIL >10MB", file=sys.stderr)
        sys.exit(1)

    with open(dst, "w", encoding="utf-8") as f:
        f.write(blob)
    print(f"ok messages={len(messages)} bytes={len(blob.encode())} patterns={len(patterns)} -> {dst}")


if __name__ == "__main__":
    main()
