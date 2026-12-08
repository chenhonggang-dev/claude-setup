---
id: plugin-version-drift
title: 插件多版本共存
severity: P1
category: override-conflict
judged_by: script
layers: 插件
fixture: rules/fixtures/plugin-version-drift
---

# plugin-version-drift — 插件多版本共存

**查什么**：插件缓存目录下同一插件存在多个版本子目录。

**怎么判**：实际加载哪个版本不由目录名决定，容易出现升级后行为没变。

**修复**：确认 manifest 里登记的版本，删掉旧版本目录。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `plugin-version-drift` 必须 PASS。
