---
id: launcher-settings-override
title: 云会话只认 launcher-settings.json
severity: P2
category: override-conflict
judged_by: script
layers: 用户
fixture: rules/fixtures/launcher-settings-override
---

# launcher-settings-override — 云端跑的时候，你的用户级设置不算数

**查什么**：`~/.claude/launcher-settings.json` 是否存在，且它与 `~/.claude/settings.json` 的 `autoMode`、`permissions` 等同名键是否一致。

**怎么判**：launcher 文件存在且同名键值不同就报；文件不存在不报。

**修复**：要改云会话（claude.ai/code）的行为，改这份 launcher 配置或服务端对应设置。别以为改了 `~/.claude/settings.json` 云上就跟着变。

**备注**：现象来源 anthropics/claude-code#115051。云会话（2.1.339）的 auto 模式安全判定只读 `/root/.claude/launcher-settings.json`，用户级和项目级的 autoMode 规则被整体忽略。这条属于「同一份配置、不同入口结论不同」：CLI 生效、云上不生效，且没有任何提示。
