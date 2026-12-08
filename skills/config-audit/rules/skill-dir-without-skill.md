---
id: skill-dir-without-skill
title: 技能目录缺 SKILL.md
severity: P2
category: broken-reference
judged_by: script
layers: 用户 / 项目 / 插件
fixture: rules/fixtures/skill-dir-without-skill
---

# skill-dir-without-skill — 技能目录缺 SKILL.md

**查什么**：技能目录存在，但里面没有 SKILL.md。

**怎么判**：目录不会被加载，只是占位。

**修复**：删除或补齐。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `skill-dir-without-skill` 必须 PASS。
