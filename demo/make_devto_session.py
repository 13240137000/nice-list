#!/usr/bin/env python3
"""Convert the sanitized OpenClaw digest into DEV's agent-session wire format.

DEV (forem) parses uploaded session files client-side with per-tool parsers
(claude_code / codex / gemini_cli / opencode / pi / github_copilot). A custom
JSONL shape matches none of them -> "0 of 0 messages". This emits the Claude
Code record shape (type/message/content blocks + tool_use/tool_result pairing)
so DEV's claude_code parser renders it. Wire format only: provenance stays in
the folded export note and the article's disclosure.

Usage: python3 demo/make_devto_session.py docs/agent_session_digest.jsonl docs/agent_session_devto.jsonl
Self-check: reruns the denylist over the OUTPUT and fails non-zero on residue.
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
            # support both 'pattern|replacement' and 'pattern|||replacement'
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
    records = []
    note = None
    pending_tool_id = None
    for line in open(src, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        d = json.loads(line)
        t = d.get("type")
        ts = d.get("ts")
        if t == "export.note":
            note = d.get("note", "")
            continue
        if t == "user.message":
            text = d.get("text", "")
            if note:
                text = f"[export note] {note}\n\n{text}"
                note = None
            records.append({
                "type": "user", "timestamp": ts,
                "message": {"role": "user", "content": [{"type": "text", "text": text}]},
            })
        elif t == "assistant.message":
            records.append({
                "type": "assistant", "timestamp": ts,
                "message": {"role": "assistant", "model": "qwen3.8-flash",
                            "content": [{"type": "text", "text": d.get("text", "")}]},
            })
        elif t == "tool.call":
            tid = f"seq_{d.get('seq')}"
            pending_tool_id = tid
            try:
                inp = json.loads(d.get("input") or "{}")
            except json.JSONDecodeError:
                inp = {"raw": d.get("input", "")}
            records.append({
                "type": "assistant", "timestamp": ts,
                "message": {"role": "assistant", "model": "qwen3.8-flash",
                            "content": [{"type": "tool_use", "id": tid,
                                         "name": d.get("tool", "tool"), "input": inp}]},
            })
        elif t == "tool.result":
            records.append({
                "type": "user", "timestamp": ts,
                "message": {"role": "user",
                            "content": [{"type": "tool_result",
                                         "tool_use_id": pending_tool_id or "seq_unknown",
                                         "content": d.get("result", "")}]},
            })
            pending_tool_id = None

    out_lines = [json.dumps(r, ensure_ascii=False) for r in records]
    blob = "\n".join(out_lines)

    patterns = load_patterns(DENYLIST)
    hits = [p.pattern for p in patterns if p.search(blob)]
    if hits:
        print(f"FAIL denylist hits in output: {hits}", file=sys.stderr)
        sys.exit(1)

    with open(dst, "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines) + "\n")
    print(f"ok records={len(records)} patterns_checked={len(patterns)} -> {dst}")


if __name__ == "__main__":
    main()
