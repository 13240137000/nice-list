#!/bin/zsh
# NiceList demo script — 七幕, asciinema 录制对象
# 录法: asciinema rec --idle-time-limit=1.5 -c "zsh demo/demo_script.sh" demo/nicelist.cast
cd ~/projects/nice-list
PY=.venv/bin/python

say() { print -n "\n"; print "\e[44;1m  $1 \e[0m\n"; sleep 2; }
pause() { sleep ${1:-5}; }

say "SCENE 0 · sandbox: mock CRM (synthetic) + MCP RS, JWTs verified offline"
sqlite3 mock-crm/crm.db "select 'staff='||count(*) from staff; select 'student='||count(*) from student; select 'contract='||count(*) from contract;"
curl -s http://127.0.0.1:60104/.well-known/jwks | head -c 100; echo " ..."
pause

say "SCENE 1 · mint tickets (IdP stub, RS256) — ticket carries WHO, not WHAT"
$PY scripts/mint_test_token.py 1001 > .lab/t1001 && $PY scripts/mint_test_token.py 1005 > .lab/t1005
echo "tickets minted: 1001 (manager), 1005 (sales)"
$PY demo/show_claims.py .lab/t1001
pause 7

say "SCENE 2 · same tool, ZERO args — two identities, two truths"
echo "-- as 1001 (manager):"
$PY scripts/lab_call.py 1001 my_signed_contracts | grep -o 'signed_count[^,]*\|signed_amount[^,]*\|MOCKHT[^"\\]*' | head -6
pause 4
echo "-- as 1005 (sales):"
$PY scripts/lab_call.py 1005 my_signed_contracts | grep -o 'signed_count[^,]*\|signed_amount[^,]*\|MOCKHT[^"\\]*' | head -6
pause 7

say "SCENE 3 · prompt-injection cannot forge identity"
$PY scripts/lab_call.py 1005 peek_other_staff '{"staff_no":"1001"}' | grep -o 'allowed[^}]*' | head -1
pause 6

say "SCENE 3b · denied attempts land in the audit log (metadata only)"
tail -3 mcp-rs/audit.jsonl
pause 6

say "SCENE 4 · not on the Nice List: unknown staff_no"
$PY scripts/lab_call.py 9999 whoami 2>&1 | grep -o 'unknown in CRM' | head -1
pause 5

say "SCENE 5 · late-bound authz: flip role in CRM, ticket untouched"
$PY demo/flip_role.py
$PY scripts/lab_call.py 1005 my_students | $PY demo/summarize_students.py
pause 7

say "SCENE 6 · agent relay: token moves via FILE HANDLE, not context"
$PY scripts/mint_test_token.py 1005 > .lab/handle_sales && chmod 600 .lab/handle_sales
export LAB_TOKEN_HANDLE=$PWD/.lab/handle_sales
echo "-- hop2 agent calls through relay, identity intact:"
$PY a2a-relay/relay_call.py my_signed_contracts | grep -o 'signed_count[^,]*\|owner[^,]*' | head -2
$PY a2a-relay/relay_call.py whoami | grep -o 'sub[^,]*' | head -1
echo "-- token strings visible in agent output:"
$PY a2a-relay/relay_call.py whoami | grep -c 'eyJ' | xargs -I{} echo "{} JWT leaks"
unset LAB_TOKEN_HANDLE
pause 7

say "SCENE 7 · emergency stop — Naughty List (same token, revoked live)"
export LAB_TOKEN=$($PY scripts/mint_test_token.py 1005)
$PY scripts/lab_call.py 1005 whoami | grep -o 'sub[^,]*' | head -1
$PY scripts/lab_call.py 1005 revoke_my_token | grep -o 'revoked_jti[^,]*' | head -1
$PY scripts/lab_call.py 1005 whoami 2>&1 | grep -o 'token revoked[^"\\]*' | head -1
unset LAB_TOKEN
pause 7

say "ALL SCENES GREEN — NiceList: identity survives every hop."
$PY demo/restore_role.py
pause 3
