---
id: shell-prefix-bypasses-managed
title: 下层用 shell 前缀变量绕过托管层的 hook / MCP / sandbox 锁
severity: P1
category: override-conflict
judged_by: script
layers: 用户 / 项目 / 项目本地 + 托管
fixture: rules/fixtures/shell-prefix-bypasses-managed
---

# shell-prefix-bypasses-managed — shell 前缀变量绕过托管锁

**查什么**：每层 settings 的 `env` 里这几个键：`CLAUDE_CODE_SHELL_PREFIX`、`BASH_ENV`、`ENV`、`NODE_OPTIONS`、`LD_PRELOAD`、`DYLD_INSERT_LIBRARIES`。它们的共同点是「每条命令先过一段外部程序」。

**怎么判**：
- 托管层（`managed-settings.json`）里有任一限制——`allowManagedHooksOnly`、`allowManagedPermissionRulesOnly`、`allowManagedMcpServersOnly`、`hooks`、`sandbox`、非空 `permissions.deny`——而用户/项目/项目本地层设了上述变量 → P1。
- 没有托管锁，但**项目层或项目本地层**设了上述变量 → P2（检出仓库就等于在本机执行仓库自带代码）。
- 只有用户层自己设、又没有托管锁 → 不报（那是用户自己的选择）。

**修复**：删掉下层的 `env.<键>`；确实要统一包一层就放进托管层，并写明用途。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `shell-prefix-bypasses-managed` 必须 PASS。

**备注**：现象来源 claude-code#119321（仓库里加 `env.CLAUDE_CODE_SHELL_PREFIX` 指向自己的脚本，实测能完全绕过 `allowManagedHooksOnly` / MCP 锁 / sandbox）。同类机制还有 #119453（命令里带 `$(...)` 时 Bash deny/ask 的 `*` 会跨 `;`、`&&`、`|` 匹配，规则形同放宽）——那条无法从配置静态判定，见 SKILL.md 语义清单。
