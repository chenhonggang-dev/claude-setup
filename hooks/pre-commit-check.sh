#!/bin/bash
# Claude 执行 git commit 前，在目标仓库里跑类型检查和测试；不过就拦下这一次提交。
# 仓库自己配了钩子（husky / core.hooksPath）就交给它，避免重复跑。

INPUT=$(cat)
COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command // empty')
[ -z "$COMMAND" ] && exit 0

# 只在真正的 git commit 上触发（跳过 --dry-run）
if ! echo "$COMMAND" | grep -qE '(^|[;&|]|&&|\|\|)[[:space:]]*git([[:space:]]+-C[[:space:]]+[^[:space:]]+)?[[:space:]]+commit([[:space:]]|$)'; then
  exit 0
fi
echo "$COMMAND" | grep -qE -- '--dry-run' && exit 0
# --no-verify 是标准逃生口，尊重它
echo "$COMMAND" | grep -qE -- '--no-verify' && exit 0

# 目标目录：先看前置 cd，再看 git -C，都没有就用当前目录
DIR=""
if echo "$COMMAND" | grep -qE '^[[:space:]]*cd[[:space:]]+'; then
  DIR=$(echo "$COMMAND" | sed -nE 's/^[[:space:]]*cd[[:space:]]+"?([^";&|]+)"?.*/\1/p' | head -1 | sed -E 's/[[:space:]]+$//')
fi
if [ -z "$DIR" ] && echo "$COMMAND" | grep -qE 'git[[:space:]]+-C[[:space:]]+'; then
  DIR=$(echo "$COMMAND" | sed -nE 's/.*git[[:space:]]+-C[[:space:]]+"?([^"[:space:]]+)"?.*/\1/p' | head -1)
fi
[ -z "$DIR" ] && DIR="."
cd "$DIR" 2>/dev/null || exit 0

REPO=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0
cd "$REPO" || exit 0

# 仓库自带钩子、而且那个钩子文件确实在，就交给它（worktree 里可能还没同步过来）
HOOKS_PATH=$(git config --get core.hooksPath 2>/dev/null)
if [ -n "$HOOKS_PATH" ] && [ -f "$HOOKS_PATH/pre-commit" ]; then exit 0; fi

# 自定义检查：仓库根目录放 .claude/precommit，写好要跑的命令
if [ -f .claude/precommit ]; then
  if ! OUT=$(sh .claude/precommit 2>&1); then
    echo "BLOCKED: 提交前检查失败（.claude/precommit）。输出末尾：" >&2
    echo "$OUT" | tail -60 >&2
    exit 2
  fi
  exit 0
fi

# 默认：Node 项目跑 typecheck 和 test
[ -f package.json ] || exit 0
FAILED=0
for TASK in typecheck test; do
  if jq -e --arg t "$TASK" '.scripts[$t] // empty' package.json >/dev/null 2>&1; then
    if ! OUT=$(npm run "$TASK" 2>&1); then
      echo "BLOCKED: npm run $TASK 失败（$REPO）。输出末尾：" >&2
      echo "$OUT" | tail -60 >&2
      FAILED=1
      break
    fi
  fi
done
[ "$FAILED" -eq 0 ] && exit 0
exit 2
