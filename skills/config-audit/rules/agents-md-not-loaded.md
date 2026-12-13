---
id: agents-md-not-loaded
title: 只有 AGENTS.md 没有 CLAUDE.md
severity: P1
category: silent-failure
judged_by: script
layers: 项目
fixture: rules/fixtures/agents-md-not-loaded
---

# agents-md-not-loaded — 规则写给了不读它的工具

**查什么**：项目根目录有 `AGENTS.md`，但没有 `CLAUDE.md` 也没有 `CLAUDE.local.md`。

**怎么判**：Claude Code 目前不读 `AGENTS.md`（支持请求 anthropics/claude-code#31005 仍未落地），三者都没有就等于这份说明完全不加载，且没有任何提示。

**修复**：新建 `CLAUDE.md`，内容只写一行 `@AGENTS.md`。其它 agent 继续读 `AGENTS.md`，两边同源，不会分叉。

**备注**：现象来源 claude-code#31005（42 评论 / 701👍）与关联的 #6235（3020👍）。AGENTS.md 正在成为跨工具事实标准，而 Claude Code 只读 CLAUDE.md，两套内容必然分叉。另外注意：CLAUDE.md 只写 `@AGENTS.md` 是官方桥接写法，属于正确做法，`agents-md-shadowed` 不会误报它。
