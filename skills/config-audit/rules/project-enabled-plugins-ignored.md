---
id: project-enabled-plugins-ignored
title: 项目级 enabledPlugins 被忽略
severity: P2
category: inert-config
judged_by: script
layers: 项目
fixture: rules/fixtures/project-enabled-plugins-ignored
---

# project-enabled-plugins-ignored — 项目级 enabledPlugins 被忽略

**查什么**：项目级 settings.json 是否声明了 `enabledPlugins`。

**怎么判**：macOS 桌面版只读用户级 `enabledPlugins`，项目级这份在桌面端不生效（CLI 正常），无报错无提示。

**修复**：插件在用户级 `~/.claude/settings.json` 里声明；项目级这段删掉，避免误以为它生效。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `project-enabled-plugins-ignored` 必须 PASS。

**备注**：现象来源：anthropics/claude-code#81225。
