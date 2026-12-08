---
id: mcp-missing-command
title: MCP 服务器命令不存在
severity: P1
category: broken-reference
judged_by: script
layers: 全局 / 项目
fixture: rules/fixtures/mcp-missing-command
---

# mcp-missing-command — MCP 服务器命令不存在

**查什么**：stdio 服务器的 command 在 PATH 里找不到。

**怎么判**：shutil.which 检查；找不到即报。远程 url 型服务器不查。

**修复**：安装该命令，或从配置里删掉这个服务器——否则它只是安静地不工作。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `mcp-missing-command` 必须 PASS。
