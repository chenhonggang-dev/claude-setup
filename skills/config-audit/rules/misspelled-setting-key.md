---
id: misspelled-setting-key
title: 配置键拼错
severity: P1
category: silent-failure
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/misspelled-setting-key
---

# misspelled-setting-key — 配置键拼错

**查什么**：settings 顶层键、`permissions` 子键与已知键名是否接近但不相等（编辑距离阈值 0.85）。

**怎么判**：拼错的键不会被识别，也不会报错，只是静默不生效。典型：`permission` 写成单数、`defualtMode` 拼错。

**修复**：按提示改成正确键名，重启会话。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `misspelled-setting-key` 必须 PASS。

**备注**：现象来源：同「配了没生效」一类；拼写错误在 JSON 里无法被工具发现。
