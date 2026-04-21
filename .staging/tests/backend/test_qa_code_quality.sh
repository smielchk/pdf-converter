#!/bin/bash
# tests/backend/test_qa_code_quality.sh — QA 代码质量扫描 (Q + SEC)
# ruff lint + ruff format check
set -euo pipefail

BACKEND_DIR="${1:-/home/raojinxiao/.openclaw/workspace/projects/pdf-converter/.staging/backend}"
PASS=0; FAIL=0; BLOCKED=0

echo "=== QA Code Quality (ruff) ==="
echo ""

if ! command -v ruff &>/dev/null; then
  echo "⏳ BLOCKED: ruff not installed"
  echo "PASS=0 FAIL=0 BLOCKED=1"
  exit 0
fi

echo "[QA_Q_001] ruff lint 检查"
LINT_OUTPUT=$(cd "$BACKEND_DIR" && ruff check app/ 2>&1 || true)
LINT_EXIT=$?

if [ $LINT_EXIT -eq 0 ]; then
  echo "  ✅ QA_Q_001: PASS (no lint errors)"
  PASS=$((PASS + 1))
else
  ERROR_COUNT=$(echo "$LINT_OUTPUT" | grep -c "error\|warning" || true)
  echo "  ❌ QA_Q_001: FAIL ($ERROR_COUNT issues)"
  echo "$LINT_OUTPUT" | head -20
  FAIL=$((FAIL + 1))
fi
echo ""

echo "[QA_Q_002] ruff format 检查"
FMT_OUTPUT=$(cd "$BACKEND_DIR" && ruff format --check app/ 2>&1 || true)
FMT_EXIT=$?

if [ $FMT_EXIT -eq 0 ]; then
  echo "  ✅ QA_Q_002: PASS (format OK)"
  PASS=$((PASS + 1))
else
  FMT_COUNT=$(echo "$FMT_OUTPUT" | tail -1 || true)
  echo "  ❌ QA_Q_002: FAIL ($FMT_COUNT)"
  echo "$FMT_OUTPUT" | head -10
  FAIL=$((FAIL + 1))
fi
echo ""

echo "[QA_SEC_RUFF] ruff 安全规则检查"
SEC_OUTPUT=$(cd "$BACKEND_DIR" && ruff check app/ --select=S 2>&1 || true)
SEC_EXIT=$?

if [ $SEC_EXIT -eq 0 ]; then
  echo "  ✅ QA_SEC_RUFF: PASS (no security issues from ruff)"
  PASS=$((PASS + 1))
else
  SEC_COUNT=$(echo "$SEC_OUTPUT" | wc -l)
  echo "  ❌ QA_SEC_RUFF: FAIL ($SEC_COUNT security findings)"
  echo "$SEC_OUTPUT" | head -20
  FAIL=$((FAIL + 1))
fi
echo ""

echo "=== Code Quality Summary ==="
echo "PASS=$PASS FAIL=$FAIL BLOCKED=$BLOCKED"
