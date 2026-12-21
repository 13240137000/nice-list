#!/usr/bin/env python3
"""Generate DEV cover image (1200x630) for NiceList."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
img = Image.new('RGB', (W, H), '#0d1117')
d = ImageDraw.Draw(img)

def font(sz, bold=False):
    path = '/System/Library/Fonts/Menlo.ttc' if not bold else '/System/Library/Fonts/Menlo.ttc'
    try:
        return ImageFont.truetype(path, sz, index=1 if bold else 0)
    except Exception:
        return ImageFont.truetype(path, sz)

f_title = font(88, True)
f_sub = font(30)
f_tag = font(22)
f_list = font(26)
f_badge = font(20, True)

# left accent bar
d.rectangle([0, 0, 10, H], fill='#3b82f6')

# title
d.text((70, 60), 'NiceList', font=f_title, fill='#e6edf3')
d.text((72, 175), 'identity survives every hop', font=f_sub, fill='#58a6ff')

# two lists
lx, ly = 72, 260
col2 = lx + 560
d.text((lx, ly), 'NICE LIST', font=f_list, fill='#3fb950')
d.text((col2, ly), 'NAUGHTY LIST', font=f_list, fill='#f85149')
rows = [
    ('valid RS256 ticket', 'prompt says "I am 1001"'),
    ('sub in CRM roster', 'token pasted in context'),
    ('row-level owner filter', 'service-account shortcut'),
    ('jti not revoked', 'stale role in ticket'),
]
for i, (a, b) in enumerate(rows):
    y = ly + 46 + i * 40
    d.text((lx + 10, y), '+ ' + a, font=f_tag, fill='#7ee787')
    d.text((col2 + 10, y), '- ' + b, font=f_tag, fill='#ff7b72')

# bottom strip: hop chain
cy = 500
d.rounded_rectangle([72, cy, W - 72, cy + 64], 12, outline='#30363d', width=2)
chain = 'user -> OpenClaw main -> subagent -> MCP RS -> audit'
x = 100
for part in chain.split(' -> '):
    d.text((x, cy + 18), part, font=f_tag, fill='#c9d1d9')
    w = d.textlength(part, font=f_tag)
    x += w
    if part != 'audit':
        d.text((x + 8, cy + 18), '->', font=f_tag, fill='#58a6ff')
        x += 8 + d.textlength('->', font=f_tag) + 8

# badge top-right
bw = 330
d.rounded_rectangle([W - bw - 40, 52, W - 40, 96], 22, fill='#1f6feb')
d.text((W - bw - 16, 62), 'OpenClaw Challenge · R2', font=f_badge, fill='#ffffff')

d.text((72, H - 40), 'synthetic data · reproducible · @veteranjack', font=f_tag, fill='#8b949e')

img.save('/Users/administrator/projects/nice-list/demo/cover_1200x630.png')
print('saved demo/cover_1200x630.png')
