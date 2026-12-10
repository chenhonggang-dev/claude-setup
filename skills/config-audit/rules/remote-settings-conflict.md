---
id: remote-settings-conflict
title: 服务端托管配置缓存与本地 settings 冲突
severity: P1
category: override-conflict
judged_by: script
layers: 用户
fixture: rules/fixtures/remote-settings-conflict
---

# remote-settings-conflict — 桌面端读的可能是另一份配置

**查什么**：`~/.claude/remote-settings.json`（桌面端缓存的服务端托管配置）与 `~/.claude/settings.json` 的同名顶层键是否同值。

**怎么判**：同名键的值不同（对象/数组按规范化 JSON 比，标量按布尔等价规则比）就报冲突，列出冲突键。文件不存在时这条不报。

**修复**：先确定你要哪一层生效。要服务端为准，就删掉本地重复项；要本地为准，接受它在这层不生效。改完服务端托管配置后，必须彻底退出桌面端（连菜单栏/托盘图标一起退），关窗口不够。

**备注**：现象来源 anthropics/claude-code#115748（关联 #84824、#105470、#96408）。管理员在控制台改了 server-managed settings，新开的 Code 会话仍用旧值，只有整体重启才生效，受影响最明显的是 `env` 里的 `OTEL_*`。根因是 `~/.claude/remote-settings.json` 缓存陈旧。同族的 #115747 更隐蔽：同一机器同一份配置，部分会话丢掉 `OTEL_RESOURCE_ATTRIBUTES`——同源配置在不同会话落地不一致，正是「声明值 vs 实际生效值」要逐项比对的理由。
