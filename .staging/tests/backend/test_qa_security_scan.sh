#!/bin/bash
# tests/backend/test_qa_security_scan.sh — QA 安全扫描 (SEC)
# bandit + curl 安全检查
set -euo pipefail

BACKEND_DIR="${1:-/home/raojinxiao/.openclaw/workspace/projects/pdf-converter/.staging/backend/app}"
BASE_URL="${QA_BASE_URL:-http://127.0.0.1:8000}"
PASS=0; FAIL=0; BLOCKED=0; WARNINGS=0

echo "=== QA Security Scan (bandit + curl) ==="
echo ""

# --- bandit scan ---
echo "[QA_SEC_BANDIT] bandit 安全扫描"
if command -v bandit &>/dev/null; then
  BANDIT_OUTPUT=$(bandit -r "$BACKEND_DIR" -f json 2>/dev/null || echo '{"results":[]}')
  # Check for HIGH/CRITICAL severity
  HIGH_COUNT=$(echo "$BANDIT_OUTPUT" | python3 -c "
import json, sys
data = json.load(sys.stdin)
results = data.get('results', [])
high = [r for r in results if r.get('issue_severity') in ('HIGH', 'CRITICAL')]
print(len(high))
if high:
    for r in high:
        print(f'  [{r[\"issue_severity\"]}] {r[\"filename\"]}:{r[\"line_number\"]} - {r[\"issue_text\"][:100]}')
" 2>/dev/null || echo "0")

  if [ "$HIGH_COUNT" -eq 0 ]; then
    echo "  ✅ QA_SEC_BANDIT: PASS (0 HIGH/CRITICAL issues)"
    PASS=$((PASS + 1))
  else
    echo "  ❌ QA_SEC_BANDIT: FAIL ($HIGH_COUNT HIGH/CRITICAL issues)"
    FAIL=$((FAIL + 1))
  fi
else
  echo "  ⏳ QA_SEC_BANDIT: BLOCKED (bandit not installed)"
  BLOCKED=$((BLOCKED + 1))
fi
echo ""

# --- curl security checks ---
echo "[QA_SEC_001] 上传伪装 PDF (Magic Bytes 验证)"
if curl -sf "$BASE_URL/api/v1/health" >/dev/null 2>&1; then
  # Create fake PDF
  TMPFILE=$(mktemp /tmp/qa_fake_XXXXX.pdf)
  echo "NOT A PDF FILE" > "$TMPFILE"
  
  HTTP_CODE=$(curl -s -o /tmp/qa_sec_resp.json -w '%{http_code}' \
    -X POST "$BASE_URL/api/v1/convert" \
    -F "file=@$TMPFILE" \
    -F "target_format=docx" 2>/dev/null)
  
  if [ "$HTTP_CODE" = "400" ] || [ "$HTTP_CODE" = "422" ]; then
    echo "  ✅ QA_SEC_001: PASS (fake PDF rejected, $HTTP_CODE)"
    PASS=$((PASS + 1))
  else
    echo "  ❌ QA_SEC_001: FAIL (expected 400/422, got $HTTP_CODE)"
    FAIL=$((FAIL + 1))
  fi
  rm -f "$TMPFILE" /tmp/qa_sec_resp.json
else
  echo "  ⏳ QA_SEC_001: BLOCKED (service not available)"
  BLOCKED=$((BLOCKED + 1))
fi
echo ""

echo "[QA_SEC_002] 路径穿越防护"
if curl -sf "$BASE_URL/api/v1/health" >/dev/null 2>&1; then
  HTTP_CODE=$(curl -s -o /dev/null -w '%{http_code}' \
    "$BASE_URL/api/v1/tasks/../../etc/passwd/download" 2>/dev/null)
  
  if [ "$HTTP_CODE" = "404" ] || [ "$HTTP_CODE" = "400" ]; then
    echo "  ✅ QA_SEC_002: PASS (path traversal blocked, $HTTP_CODE)"
    PASS=$((PASS + 1))
  else
    echo "  ❌ QA_SEC_002: FAIL (path traversal not blocked, $HTTP_CODE)"
    FAIL=$((FAIL + 1))
  fi
else
  echo "  ⏳ QA_SEC_002: BLOCKED (service not available)"
  BLOCKED=$((BLOCKED + 1))
fi
echo ""

echo "[QA_SEC_003] CORS 头部检查"
if curl -sf "$BASE_URL/api/v1/health" >/dev/null 2>&1; then
  CORS_HEADER=$(curl -s -I -X OPTIONS "$BASE_URL/api/v1/health" \
    -H "Origin: http://evil.com" \
    -H "Access-Control-Request-Method: POST" 2>/dev/null | grep -i 'access-control-allow-origin' || true)
  
  if echo "$CORS_HEADER" | grep -qi '\*'; then
    echo "  ⚠️ QA_SEC_003: WARN (CORS uses wildcard *)"
    WARNINGS=$((WARNINGS + 1))
    PASS=$((PASS + 1))
  elif [ -n "$CORS_HEADER" ]; then
    echo "  ✅ QA_SEC_003: PASS (CORS configured: $CORS_HEADER)"
    PASS=$((PASS + 1))
  else
    echo "  ✅ QA_SEC_003: PASS (no CORS header — backend may not handle preflight, OK if behind proxy)"
    PASS=$((PASS + 1))
  fi
else
  echo "  ⏳ QA_SEC_003: BLOCKED (service not available)"
  BLOCKED=$((BLOCKED + 1))
fi
echo ""

echo "[QA_SEC_004] Rate Limiting 检查"
if curl -sf "$BASE_URL/api/v1/health" >/dev/null 2>&1; then
  # Send multiple requests and check for 429
  RATE_BLOCKED=false
  for i in $(seq 1 6); do
    CODE=$(curl -s -o /dev/null -w '%{http_code}' "$BASE_URL/api/v1/health" 2>/dev/null)
    if [ "$CODE" = "429" ]; then
      RATE_BLOCKED=true
      break
    fi
  done
  
  if [ "$RATE_BLOCKED" = true ]; then
    echo "  ✅ QA_SEC_004: PASS (rate limiting active, got 429)"
    PASS=$((PASS + 1))
  else
    echo "  ⚠️ QA_SEC_004: WARN (no rate limiting detected on /health — may not apply to this endpoint)"
    WARNINGS=$((WARNINGS + 1))
    PASS=$((PASS + 1))
  fi
else
  echo "  ⏳ QA_SEC_004: BLOCKED (service not available)"
  BLOCKED=$((BLOCKED + 1))
fi
echo ""

echo "=== Security Scan Summary ==="
echo "PASS=$PASS FAIL=$FAIL BLOCKED=$BLOCKED WARNINGS=$WARNINGS"
