#!/usr/bin/env bash
# Phase 3b end-to-end: starts an activation, opens a WebSocket,
# streams events, resolves the exception, verifies completion.
#
# Requires: jq, curl, python3 with 'websockets' library (pip install websockets)
# On macOS websocat has known issues; this script uses Python as the WS client.

set -euo pipefail

BASE="http://localhost:8001"

# Locate the Python binary inside the project venv if present
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PY="$SCRIPT_DIR/../.venv/bin/python3"
PYTHON="${VENV_PY:-python3}"
[ -x "$VENV_PY" ] && PYTHON="$VENV_PY"

echo "1. Loading demo protocol..."
PROTOCOL=$(curl -s "$BASE/activations/demo-protocol" | jq -r .text)
if [ -z "$PROTOCOL" ]; then
    echo "ERROR: Could not load demo protocol. Is the backend running on port 8001?"
    exit 1
fi
echo "   Protocol loaded (${#PROTOCOL} chars)"

echo "2. Starting activation..."
RESPONSE=$(curl -s -X POST "$BASE/activations" \
    -H "Content-Type: application/json" \
    -d "$(jq -n --arg p "$PROTOCOL" '{protocol_synopsis: $p, target_countries: ["US","DE","FR","JP","UK","BR"]}')")
ACTIVATION_ID=$(echo "$RESPONSE" | jq -r .activation_id)
if [ -z "$ACTIVATION_ID" ] || [ "$ACTIVATION_ID" = "null" ]; then
    echo "ERROR: Could not start activation. Response: $RESPONSE"
    exit 1
fi
echo "   activation_id=$ACTIVATION_ID"

echo "3. Connecting WebSocket and capturing events (Python client)..."
EVENTS_FILE=$(mktemp)

# Python WS client: captures all events for 20s, also handles exception resolve trigger
"$PYTHON" - "$ACTIVATION_ID" "$BASE" "$EVENTS_FILE" <<'PYEOF' &
import asyncio, json, sys, urllib.request

activation_id = sys.argv[1]
base = sys.argv[2]
events_file = sys.argv[3]

async def main():
    import websockets
    uri = f"ws{base[4:]}/ws/activations/{activation_id}"
    events = []

    async def ws_reader():
        try:
            async with websockets.connect(uri) as ws:
                deadline = asyncio.get_event_loop().time() + 22
                while asyncio.get_event_loop().time() < deadline:
                    try:
                        msg = await asyncio.wait_for(ws.recv(), timeout=1.0)
                        data = json.loads(msg)
                        events.append(data)
                    except asyncio.TimeoutError:
                        pass
                    except Exception:
                        break
        except Exception as e:
            print(f"WS error: {e}", file=sys.stderr)

    task = asyncio.create_task(ws_reader())
    await asyncio.sleep(1)

    # Poll for blocked state and resolve
    for _ in range(12):
        await asyncio.sleep(1)
        try:
            r = urllib.request.urlopen(f"{base}/activations/{activation_id}/state")
            state = json.loads(r.read())
            contract_state = state["state"]["agent_statuses"]["contract"]["state"]
            if contract_state == "blocked":
                exc_id = state["state"]["exceptions"][0]["exception_id"]
                req = urllib.request.Request(
                    f"{base}/activations/{activation_id}/exceptions/{exc_id}/resolve",
                    data=json.dumps({"action": "approve", "payload": {}}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                urllib.request.urlopen(req)
                break
        except Exception:
            pass

    await task
    with open(events_file, "w") as f:
        for e in events:
            f.write(json.dumps(e) + "\n")

asyncio.run(main())
PYEOF

PY_PID=$!

echo "   Waiting up to 25s for capture to finish..."
wait $PY_PID 2>/dev/null || true

echo ""
echo "4. Event summary:"
echo "   Total events captured: $(wc -l < "$EVENTS_FILE" | tr -d ' ')"
echo "   Event types observed:"
python3 -c "
import json, sys, collections
events = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
counts = collections.Counter(e.get('type','?') for e in events)
for t, c in sorted(counts.items(), key=lambda x: -x[1]):
    print(f'      {c:4d}  {t}')
" "$EVENTS_FILE"

echo ""
echo "5. Checking required event types..."
REQUIRED=("agent_status_changed" "agent_completed" "exception_raised" "exception_resolved" "kpis_updated" "activation_completed" "ping")
ALL_PASS=true
for ev in "${REQUIRED[@]}"; do
    if python3 -c "
import json, sys
events = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
sys.exit(0 if any(e.get('type') == sys.argv[2] for e in events) else 1)
" "$EVENTS_FILE" "$ev" 2>/dev/null; then
        echo "   ✓ $ev"
    else
        echo "   ✗ $ev MISSING"
        ALL_PASS=false
    fi
done

echo ""
echo "6. Verifying single-fire activation_completed:"
COMPLETED_COUNT=$(python3 -c "
import json, sys
events = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
print(sum(1 for e in events if e.get('type') == 'activation_completed'))
" "$EVENTS_FILE")
if [ "$COMPLETED_COUNT" = "1" ]; then
    echo "   ✓ activation_completed fired exactly once"
else
    echo "   ✗ activation_completed fired $COMPLETED_COUNT times (expected 1)"
    ALL_PASS=false
fi

rm -f "$EVENTS_FILE"
echo ""
if [ "$ALL_PASS" = "true" ]; then
    echo "Phase 3b verification complete! All checks passed."
else
    echo "Phase 3b verification: some checks FAILED (see above)."
    exit 1
fi
