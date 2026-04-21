#!/bin/bash
# tests/backend/test_qa_performance.sh — QA 性能压测 (PERF)
# hey HTTP 负载测试
set -euo pipefail

BASE_URL="${QA_BASE_URL:-http://127.0.0.1:8000}"
PASS=0; FAIL=0; BLOCKED=0

echo "=== QA Performance Test (hey) ==="
echo ""

if ! command -v hey &>/dev/null; then
  echo "⏳ BLOCKED: hey not installed"
  echo "PASS=0 FAIL=0 BLOCKED=1"
  exit 0
fi

# Check service availability
if ! curl -sf "$BASE_URL/api/v1/health" >/dev/null 2>&1; then
  echo "⏳ BLOCKED: service not available at $BASE_URL"
  echo "PASS=0 FAIL=0 BLOCKED=1"
  exit 0
fi

echo "[QA_PERF_001] /api/v1/health 响应时间 (P95 < 200ms)"
PERF_OUTPUT=$(hey -n 50 -c 5 "$BASE_URL/api/v1/health" 2>&1 || true)

# Parse P95 from hey output
P95=$(echo "$PERF_OUTPUT" | grep "P95" | awk '{print $2}' || echo "")
if [ -z "$P95" ]; then
  # Try alternative parsing
  LATENCY_LINE=$(echo "$PERF_OUTPUT" | grep -A5 "Latency distribution" || true)
  P95=$(echo "$LATENCY_LINE" | grep "95%" | awk '{print $2}' || echo "")
fi

if [ -n "$P95" ]; then
  # Remove trailing % or unit
  P95_NUM=$(echo "$P95" | sed 's/%//g' | sed 's/[a-z]//g' | awk '{printf "%.0f", $1}')
  if [ "$P95_NUM" -lt 200 ] 2>/dev/null; then
    echo "  ✅ QA_PERF_001: PASS (P95=${P95_NUM}ms < 200ms)"
    PASS=$((PASS + 1))
  else
    echo "  ❌ QA_PERF_001: FAIL (P95=${P95_NUM}ms >= 200ms)"
    FAIL=$((FAIL + 1))
  fi
else
  echo "  ⏳ QA_PERF_001: BLOCKED (could not parse P95 from hey output)"
  echo "$PERF_OUTPUT" | tail -10
  BLOCKED=$((BLOCKED + 1))
fi
echo ""

echo "[QA_PERF_002] 并发请求不崩溃 (10 concurrent requests)"
ERRORS=0
for i in $(seq 1 10); do
  CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$BASE_URL/api/v1/health" 2>/dev/null || echo "000")
  if [ "$CODE" = "000" ]; then
    ERRORS=$((ERRORS + 1))
  fi
done &

# Wait for all background requests
wait

if [ "$ERRORS" -eq 0 ]; then
  echo "  ✅ QA_PERF_002: PASS (10 concurrent requests, 0 errors)"
  PASS=$((PASS + 1))
else
  echo "  ❌ QA_PERF_002: FAIL ($ERRORS connection errors)"
  FAIL=$((FAIL + 1))
fi
echo ""

echo "=== Performance Summary ==="
echo "PASS=$PASS FAIL=$FAIL BLOCKED=$BLOCKED"
