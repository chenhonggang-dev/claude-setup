---
id: ask-inert-in-auto-mode
title: auto/bypass 模式下 ask 规则永不弹窗
severity: P0
category: silent-failure
judged_by: script
layers: 用户 / 项目 / 项目本地
fixture: rules/fixtures/ask-inert-in-auto-mode
---

# ask-inert-in-auto-mode — ask 规则在 auto 模式下是死的

**查什么**：`permissions.defaultMode` 是 `auto` 或 `bypassPermissions` 时，`permissions.ask` 是否非空。

**怎么判**：两种模式都不会弹确认——`ask` 写下的「先问我」在运行时根本不执行。any ask 条目即判定。`acceptEdits` 不算，它只自动接受编辑，Bash 的 ask 照常生效。

**修复**：必须拦的命令搬进 `permissions.deny`（auto 模式下 deny 仍然生效）；只想要确认的，把 `defaultMode` 改回 `"default"`。

**验证**：改完实际执行一条本该问你的命令，看它是否真的弹窗；不要只看配置在不在。

**备注**：现象来源 anthropics/claude-code#83766。8 组对照实验中，4 条命中 ask 的命令全部被 auto 模式直接放行，破坏性效果真实执行。这是「配置写了 ≠ 约束生效」最典型的形态：文件里白纸黑字写着要确认，运行时零提示。
