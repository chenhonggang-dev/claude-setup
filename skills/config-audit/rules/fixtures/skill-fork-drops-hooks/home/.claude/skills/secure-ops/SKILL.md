---
name: secure-ops
description: 带安全校验的操作流程
context: fork
hooks:
  PreToolUse:
    - matcher: Bash
      hooks:
        - type: command
          command: "$HOME/.claude/hooks/guard.sh"
---

# secure-ops

所有命令先经过安全校验。
