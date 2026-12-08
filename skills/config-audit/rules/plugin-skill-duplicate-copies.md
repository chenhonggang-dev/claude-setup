---
id: plugin-skill-duplicate-copies
title: 插件技能磁盘双副本
severity: P2
category: redundant
judged_by: script
layers: 插件
fixture: rules/fixtures/plugin-skill-duplicate-copies
---

# plugin-skill-duplicate-copies — 插件技能磁盘双副本

**查什么**：同一插件技能在 marketplace 和 cache 各有一份。

**怎么判**：属正常安装布局，一般无需处理；只在怀疑加载了旧版时才有意义。

**修复**：重装插件。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `plugin-skill-duplicate-copies` 必须 PASS。
