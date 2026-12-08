---
id: bypass-permissions
title: 项目级开了 bypassPermissions
severity: P0
category: dangerous-permission
judged_by: script
layers: 项目
fixture: rules/fixtures/bypass-permissions
---

# bypass-permissions — 项目级开了 bypassPermissions

**查什么**：项目 settings 的 permissions.defaultMode 为 bypassPermissions。

**怎么判**：字符串匹配，不区分大小写。

**修复**：项目级不要开 bypass；改用 allow 列表逐条放行具体命令。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `bypass-permissions` 必须 PASS。
