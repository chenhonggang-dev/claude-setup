---
id: disable-all-hooks-inert
title: disableAllHooks 开着，hooks 还写着
severity: P1
category: inert-config
judged_by: script
layers: 用户 / 项目 / 项目本地
fixture: rules/fixtures/disable-all-hooks-inert
---

# disable-all-hooks-inert — 开关关掉了，保护还在"看起来在"

**查什么**：任意一层 settings 里 `disableAllHooks` 为真，同时任意一层里 `hooks` 非空。

**怎么判**：两者同时成立就报。`disableAllHooks` 是全局开关，一开所有事件的 hook 都不执行，即使 hooks 段写得再完整。

**修复**：二选一——关掉 `disableAllHooks`，或者删掉 hooks 段。留着两套互相矛盾的配置，下次看到 hooks 段的人（包括几个月后的你）会以为保护还在。

**备注**：现象来源 claude-code#82309（Routine 标记为自动禁用，却仍每 5 分钟跑一次、连跑 10 天），以及 hermes-agent#168923（同一个开关在一处生效、另一处被绕过）。共同形态是「面板/配置显示的状态与真实执行状态背离」，而配置最重要的一条性质是可读——读出来是 A，执行是 B，比没有配置更危险。
