---
id: plugin-skill-undeclared
title: 插件技能未写进清单
severity: P2
category: inert-config
judged_by: script
layers: 插件
fixture: rules/fixtures/plugin-skill-undeclared
---

# plugin-skill-undeclared — 插件技能未写进清单

**查什么**：插件 skills/ 目录下存在 SKILL.md，但路径不在 plugin.json 的 skills 列表里。

**怎么判**：是否加载取决于实现和版本，不能假定它生效。

**修复**：升级插件或给上游提 issue；升级前别删用户级副本，否则可能两边都没有。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `plugin-skill-undeclared` 必须 PASS。
**备注**：实测：mattpocock 插件 misc/ 下的技能目前仍会被加载，但清单里确实没有它们。