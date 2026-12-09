---
id: env-shadowed-by-process
title: 环境变量压过 settings.env
severity: P1
category: override-conflict
judged_by: script
layers: 用户
fixture: rules/fixtures/env-shadowed-by-process
---

# env-shadowed-by-process — 环境变量压过 settings.env

**查什么**：`settings.json` 的 `env` 与当前 shell 环境里同名的变量值是否不同。

**怎么判**：同一个变量在两处声明且值不同时，从配置上无法判断实际生效的是哪一个；改了 settings.json 也可能没有任何效果。

**修复**：把值收敛到一处：删掉 shell 里那份，或从 `settings.env` 删掉；再用 `/status` 确认实际生效值。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `env-shadowed-by-process` 必须 PASS。

**备注**：现象来源：farion1231/cc-switch#10362（系统级配置压过工具写入的用户级配置，全程零提示）。
