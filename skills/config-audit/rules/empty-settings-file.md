---
id: empty-settings-file
title: 空 settings 文件
severity: P2
category: redundant
judged_by: script
layers: 项目
fixture: rules/fixtures/empty-settings-file
---

# empty-settings-file — 空 settings 文件

**查什么**：settings.json / settings.local.json 内容是空对象或空数组。

**怎么判**：不产生任何行为，只会让人误以为这里配过东西。

**修复**：删除。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `empty-settings-file` 必须 PASS。
