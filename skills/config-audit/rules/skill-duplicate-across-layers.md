---
id: skill-duplicate-across-layers
title: 同名技能多副本
severity: P1
category: override-conflict
judged_by: script
layers: 用户 / 插件
fixture: rules/fixtures/skill-duplicate-across-layers
---

# skill-duplicate-across-layers — 同名技能多副本

**查什么**：同一个技能名同时存在于 ~/.claude/skills 和插件目录（marketplace 或 cache）。

**怎么判**：两处内容可能不同，加载哪份取决于解析顺序，肉眼看不出来。

**修复**：确定唯一来源后删掉另一处；删之前比对内容，可能有本地改动。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `skill-duplicate-across-layers` 必须 PASS。
