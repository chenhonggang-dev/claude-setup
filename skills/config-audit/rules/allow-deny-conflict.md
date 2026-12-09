---
id: allow-deny-conflict
title: allow 被 deny 顶掉
severity: P1
category: silent-failure
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/allow-deny-conflict
---

# allow-deny-conflict — allow 被 deny 顶掉

**查什么**：同一条规则同时出现在 `permissions.allow` 与 `permissions.deny`；或 allow 的具体规则被 deny 的整工具规则覆盖。

**怎么判**：deny 优先于 allow。写进 allow 的那几条永远不会生效，用户会以为是自己 pin 错了命令前缀。

**修复**：从 allow 删掉冲突条目，或把 deny 收窄到具体命令。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `allow-deny-conflict` 必须 PASS。

**备注**：现象来源：claude-code#105099（allow 与 hook 都试过仍被无视）里可以静态取到的那一半。
