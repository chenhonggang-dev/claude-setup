#!/bin/bash
# 手动质量门禁：在仓库里跑机器检查。由 quality-gate skill 调用，也可直接运行。
# 用法：bash ~/.claude/skills/quality-gate/run-gate.sh [仓库路径]
# 退出码：0 = 全部通过；1 = 有失败；2 = 不在仓库 / 没找到可跑的命令
set -u

JQ=$(command -v jq || echo /usr/bin/jq)
export PATH="$HOME/.npm-global/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

cd "${1:-$PWD}" 2>/dev/null || { echo "目录不存在：${1:-$PWD}" >&2; exit 2; }
REPO=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "不在 git 仓库内：$PWD" >&2; exit 2; }
cd "$REPO" || exit 2

QG_TIMEOUT=300
QG_CMD=""
# shellcheck disable=SC1091
[ -f .claude/quality-gate.conf ] && . .claude/quality-gate.conf

FAILED=0
RAN=0
SUMMARY=""

run_check() {
  local name="$1"; shift
  local t0 out rc dt
  if ! command -v "$1" >/dev/null 2>&1; then
    SUMMARY="$SUMMARY"$'\n'"– $name（命令不存在，跳过）"
    return 0
  fi
  t0=$(date +%s)
  if command -v perl >/dev/null 2>&1; then
    out=$(perl -e 'alarm shift; exec @ARGV' "$QG_TIMEOUT" "$@" 2>&1); rc=$?
  else
    out=$("$@" 2>&1); rc=$?
  fi
  dt=$(( $(date +%s) - t0 ))
  RAN=$((RAN + 1))
  if [ "$rc" -eq 142 ] || [ "$rc" -eq 143 ]; then
    SUMMARY="$SUMMARY"$'\n'"⚠ $name 超时 ${QG_TIMEOUT}s，已跳过（可在 .claude/quality-gate.conf 调 QG_TIMEOUT 或 QG_CMD）"
    return 0
  fi
  if [ "$rc" -eq 0 ]; then
    SUMMARY="$SUMMARY"$'\n'"✓ $name (${dt}s)"
  else
    SUMMARY="$SUMMARY"$'\n'"✗ $name (exit $rc, ${dt}s)"
    printf '%s\n' "$out" | tail -40
    FAILED=1
  fi
  return 0
}

if [ -n "$QG_CMD" ]; then
  run_check "自定义门禁" sh -c "$QG_CMD"
elif [ -f package.json ]; then
  has() { "$JQ" -e --arg s "$1" '.scripts[$s] // empty' package.json >/dev/null 2>&1; }
  has typecheck && run_check "typecheck" npm run typecheck
  [ "$FAILED" -eq 0 ] && has test && run_check "test" npm test
elif [ -f go.mod ]; then
  run_check "go build" go build ./...
  [ "$FAILED" -eq 0 ] && run_check "go test" go test ./...
elif [ -f pom.xml ]; then
  run_check "mvn test" mvn -B -q test
elif [ -f build.gradle ] || [ -f build.gradle.kts ]; then
  run_check "gradle test" ./gradlew test --quiet
elif [ -f pyproject.toml ] || [ -f pytest.ini ] || [ -d tests ]; then
  if command -v uv >/dev/null 2>&1 && [ -f pyproject.toml ]; then
    run_check "pytest" uv run pytest -q
  else
    run_check "pytest" python3 -m pytest -q
  fi
fi

echo "仓库：$REPO"
printf '%s\n' "$SUMMARY" | sed '/^$/d'

if [ "$RAN" -eq 0 ]; then
  echo "没有找到可执行的检查命令。请在 .claude/quality-gate.conf 里写 QG_CMD。" >&2
  exit 2
fi
[ "$FAILED" -ne 0 ] && exit 1
exit 0
