#!/bin/bash
# tests/backend/test_qa_type_check.sh — QA 类型检查 (Q-Type)
# mypy 静态类型检查
set -euo pipefail

BACKEND_DIR="${1:-/home/raojinxiao/.openclaw/workspace/projects/pdf-converter/.staging/backend}"
PASS=0; FAIL=0; BLOCKED=0

echo "=== QA Type Check (mypy) ==="
echo ""

if ! command -v mypy &>/dev/null; then
  echo "⏳ BLOCKED: mypy not installed"
  echo "PASS=0 FAIL=0 BLOCKED=1"
  exit 0
fi

echo "[QA_Q_TYPE_001] mypy 类型检查"
MYPY_OUTPUT=$(cd "$BACKEND_DIR" && mypy app/ --ignore-missing-imports --no-error-summary 2>&1 || true)
MYPY_EXIT=$?

ERROR_COUNT=$(echo "$MYPY_OUTPUT" | grep -c "error:" || true)

if [ "$ERROR_COUNT" -eq 0 ]; then
  echo "  ✅ QA_Q_TYPE_001: PASS (no type errors)"
  PASS=$((PASS + 1))
else
  echo "  ❌ QA_Q_TYPE_001: FAIL ($ERROR_COUNT type errors)"
  echo "$MYPY_OUTPUT" | head -20
  FAIL=$((FAIL + 1))
fi
echo ""

echo "=== Type Check Summary ==="
echo "PASS=$PASS FAIL=$FAIL BLOCKED=$BLOCKED"
