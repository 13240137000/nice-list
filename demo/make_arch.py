#!/usr/bin/env python3
"""Generate architecture diagram (1200x680) for the DEV article."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 680
img = Image.new('RGB', (W, H), '#0d1117')
d = ImageDraw.Draw(img)

def font(sz, bold=False):
    return ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', sz, index=1 if bold else 0)

f_h = font(30, True)
f_box = font(22, True)
f_sm = font(17)
f_note = font(19)

d.text((60, 30), 'NiceList — identity path across hops', font=f_h, fill='#e6edf3')

def box(x, y, w, h, title, lines, color):
    d.rounded_rectangle([x, y, x + w, y + h], 14, fill='#161b22', outline=color, width=3)
    d.text((x + 18, y + 14), title, font=f_box, fill=color)
    for i, ln in enumerate(lines):
        d.text((x + 18, y + 52 + i * 27), ln, font=f_sm, fill='#adbac7')

def arrow(x1, y1, x2, y2, label, color='#58a6ff'):
    d.line([x1, y1, x2, y2], fill=color, width=3)
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    for s in (-0.5, 0.5):
        d.line([x2, y2, x2 - 16 * math.cos(ang + s), y2 - 16 * math.sin(ang + s)], fill=color, width=3)
    mx, my = (x1 + x2) // 2, (y1 + y2) // 2
    d.text((mx - d.textlength(label, font=f_sm) // 2, my - 30), label, font=f_sm, fill='#79c0ff')

# row 1
box(60, 110, 250, 150, 'IdP (stub)', ['RS256 sign', 'JWKS endpoint', 'claims: sub only'], '#bc8cff')
box(420, 110, 300, 150, 'OpenClaw main', ['holds ticket file', 'chmod 600', 'spawns subagent'], '#3fb950')
box(840, 110, 300, 150, 'subagent (hop 2)', ['sees HANDLE PATH', 'never the token', 'relay_call.py'], '#3fb950')
arrow(310, 185, 420, 185, 'ticket')
arrow(720, 185, 840, 185, 'handle path')

# row 2
box(840, 360, 300, 160, 'MCP Resource Server', ['JWKS verify (offline)', 'sub -> live CRM', 'row-level SQL'], '#f0883e')
box(420, 360, 300, 160, 'mock CRM (SQLite)', ['staff 12 · students 240', 'contracts 180', 'roles = truth'], '#f0883e')
box(60, 360, 250, 160, 'audit.jsonl', ['sub / action /', 'scope / n only', 'no business data'], '#8b949e')
arrow(990, 260, 990, 360, 'Bearer JWT')
arrow(840, 440, 720, 440, 'check now')
arrow(420, 440, 310, 440, 'logged')

# bottom invariant strip
d.rounded_rectangle([60, 560, W - 60, 640], 14, outline='#30363d', width=2)
inv = '1 no token in context   2 re-verify every hop   3 authz is late-bound'
d.text((90, 585), inv, font=f_note, fill='#58a6ff')

img.save('/Users/administrator/projects/nice-list/demo/architecture.png')
print('saved demo/architecture.png')
