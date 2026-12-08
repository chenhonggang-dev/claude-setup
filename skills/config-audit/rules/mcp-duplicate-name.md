---
id: mcp-duplicate-name
title: 同名 MCP 服务器被静默覆盖
severity: P1
category: override-conflict
judged_by: script
layers: 全局 / 项目
fixture: rules/fixtures/mcp-duplicate-name
---

# mcp-duplicate-name — 同名 MCP 服务器被静默覆盖

**查什么**：同一个服务器名同时出现在 ~/.claude.json 的 mcpServers 和项目级（.mcp.json 或 projects 条目）。

**怎么判**：项目级生效，全局那份不生效。两处命令不同，就是典型的改了一个地方以为生效了。

**修复**：只保留一处；删掉不生效的那份。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `mcp-duplicate-name` 必须 PASS。
