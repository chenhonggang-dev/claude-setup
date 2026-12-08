---
id: agents-md-shadowed
title: AGENTS.md 被顶掉
severity: P0
category: silent-failure
judged_by: script
layers: 项目
fixture: rules/fixtures/agents-md-shadowed
---

# agents-md-shadowed — AGENTS.md 被顶掉

**查什么**：项目根目录同时存在 AGENTS.md 和 CLAUDE.md（或 CLAUDE.local.md）。

**怎么判**：默认 instructionFiles 模式（claude-md-or-agents-md）下，只要存在 CLAUDE.md 或 CLAUDE.local.md，AGENTS.md 整体不加载，包括父目录里的。无警告。

**修复**：二选一：把 AGENTS.md 内容并入 CLAUDE.md 后删掉 AGENTS.md；或删掉 CLAUDE.md 只留 AGENTS.md。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `agents-md-shadowed` 必须 PASS。
**备注**：现象来源：anthropics/claude-code#96117，5/5 可复现。