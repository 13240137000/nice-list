#!/bin/zsh
# hop2_selftest.sh — 验证句柄透传: 第二跳调用成功 且 输出零 token 原文
cd ~/projects/nice-list
export LAB_TOKEN_HANDLE=$PWD/.lab/handle_sales
out=$(.venv/bin/python a2a-relay/relay_call.py my_signed_contracts 2>&1)
echo "$out" | grep -q 'owner..:..1005' && echo HOP2-CONTRACTS-1005-OK
echo "$out" | grep -q 'eyJ' && echo "TOKEN-LEAKED-BAD" || echo TOKEN-NEVER-IN-OUTPUT-OK
