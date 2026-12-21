#!/usr/bin/env python3
"""Show the claims inside a minted ticket (demo helper)."""
import base64, json, sys
raw = open(sys.argv[1]).read().strip().split('.')[1]
raw += '=' * (-len(raw) % 4)
print("claims inside a ticket:", json.dumps(json.loads(base64.urlsafe_b64decode(raw)), ensure_ascii=False)[:200])
