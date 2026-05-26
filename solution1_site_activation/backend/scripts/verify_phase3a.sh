#!/usr/bin/env bash
# Phase 3a end-to-end verification: kick off an activation,
# poll state, resolve the exception, verify final state.
# Usage: ./scripts/verify_phase3a.sh
# Requires: jq, curl, backend running on localhost:8001

set -euo pipefail

BASE="http://localhost:8001"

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

echo "3. Polling state every 1s until Contract hits blocked..."
EXC_ID=""
for i in {1..20}; do
    sleep 1
    STATE=$(curl -s "$BASE/activations/$ACTIVATION_ID/state")
    CONTRACT_STATE=$(echo "$STATE" | jq -r .state.agent_statuses.contract.state)
    EXC_COUNT=$(echo "$STATE" | jq -r '.state.exceptions | length')
    COMPLETION=$(echo "$STATE" | jq -r '.state.kpis.completion_pct')
    echo "   poll $i: contract=$CONTRACT_STATE, exceptions=$EXC_COUNT, completion=${COMPLETION}%"
    if [ "$CONTRACT_STATE" = "blocked" ]; then
        EXC_ID=$(echo "$STATE" | jq -r '.state.exceptions[0].exception_id')
        EXC_TITLE=$(echo "$STATE" | jq -r '.state.exceptions[0].title')
        echo "   exception raised: $EXC_ID"
        echo "   title: $EXC_TITLE"
        break
    fi
done

if [ -z "$EXC_ID" ] || [ "$EXC_ID" = "null" ]; then
    echo "ERROR: Contract Agent never reached blocked state within 20 polls"
    echo "Final state:"
    curl -s "$BASE/activations/$ACTIVATION_ID/state" | jq .
    exit 1
fi

echo "4. Resolving exception with approve..."
RESOLVE_RESPONSE=$(curl -s -X POST "$BASE/activations/$ACTIVATION_ID/exceptions/$EXC_ID/resolve" \
    -H "Content-Type: application/json" \
    -d '{"action":"approve","payload":{}}')
echo "$RESOLVE_RESPONSE" | jq .
RESOLVE_STATUS=$(echo "$RESOLVE_RESPONSE" | jq -r .status)
if [ "$RESOLVE_STATUS" != "resumed" ]; then
    echo "ERROR: Resolution returned unexpected status: $RESOLVE_STATUS"
    exit 1
fi

echo "5. Polling until all agents done..."
for i in {1..20}; do
    sleep 1
    STATE=$(curl -s "$BASE/activations/$ACTIVATION_ID/state")
    PCT=$(echo "$STATE" | jq -r .state.kpis.completion_pct)
    OVERALL=$(echo "$STATE" | jq -r .status)
    echo "   poll $i: completion=${PCT}%, status=$OVERALL"
    if [ "$PCT" = "100" ]; then
        break
    fi
done

echo ""
echo "6. Final state summary:"
FINAL=$(curl -s "$BASE/activations/$ACTIVATION_ID/state")
echo "$FINAL" | jq '{
    status: .status,
    completion_pct: .state.kpis.completion_pct,
    days_saved: .state.kpis.days_saved,
    cost_saved_usd: .state.kpis.cost_saved_usd,
    agents: (.state.agent_statuses | to_entries | map({key: .key, state: .value.state})),
    sites_selected: (.state.site_selection.ranked_sites | length),
    redlines_count: (.state.contract.redlines | length),
    budget_savings: .state.budget.savings_vs_baseline_usd,
    exception_status: .state.exceptions[0].status
}'

# Validate final state
FINAL_PCT=$(echo "$FINAL" | jq -r '.state.kpis.completion_pct')
SITES=$(echo "$FINAL" | jq -r '.state.site_selection.ranked_sites | length')
EXC_STATUS=$(echo "$FINAL" | jq -r '.state.exceptions[0].status')
SAVINGS=$(echo "$FINAL" | jq -r '.state.budget.savings_vs_baseline_usd')

echo ""
echo "=== Verification Checks ==="
[ "$FINAL_PCT" = "100" ] && echo "✓ completion_pct = 100" || echo "✗ completion_pct = $FINAL_PCT (expected 100)"
[ "$SITES" = "14" ] && echo "✓ sites_selected = 14" || echo "✗ sites_selected = $SITES (expected 14)"
[ "$EXC_STATUS" = "resolved" ] && echo "✓ exception_status = resolved" || echo "✗ exception_status = $EXC_STATUS (expected resolved)"

# Check savings are in expected range ($1M-$5M)
SAVINGS_INT=$(echo "$SAVINGS" | jq -r 'floor | tostring' 2>/dev/null || echo "0")
if python3 -c "exit(0 if 1000000 <= float('$SAVINGS') <= 5000000 else 1)"; then
    echo "✓ budget_savings = \$$(python3 -c "print(f'{float(\"$SAVINGS\"):,.0f}')")"
else
    echo "⚠ budget_savings = $SAVINGS (expected $1M-$5M range)"
fi

echo ""
echo "Phase 3a verification complete!"
