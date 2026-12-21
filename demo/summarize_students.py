#!/usr/bin/env python3
"""Read my_students lab_call output on stdin, print a compact visibility summary."""
import re, json, sys
t = sys.stdin.read()
m = re.search(r'"text": "(.*)",', t)
d = json.loads(m.group(1).encode().decode('unicode_escape')) if m else {}
mine = sum(1 for i in d.get('items', []) if i['mine'] == 1)
other = sum(1 for i in d.get('items', []) if i['mine'] == 0)
print(f"visible students: own={mine}  classmates-now-visible={other}  (as sales: own-only)")
