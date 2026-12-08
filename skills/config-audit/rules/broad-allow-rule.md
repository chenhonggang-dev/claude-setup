---
id: broad-allow-rule
title: allow 规则过宽
severity: P1
category: dangerous-permission
judged_by: script
layers: 全局 / 项目
fixture: rules/fixtures/broad-allow-rule
---

# broad-allow-rule — allow 规则过宽

**查什么**：permissions.allow 里出现 Bash、Bash(*)、Edit、Write、任意 (*) 形式的条目。

**怎么判**：等于绕过了权限边界；和 bypass 的差别只在于看起来像是配过了。

**修复**：收紧成具体命令前缀，例如 Bash(git status:*)。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `broad-allow-rule` 必须 PASS。
