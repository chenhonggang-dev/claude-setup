---
id: plugin-enabled-but-missing
title: 插件启用了，但市场没注册或没安装
severity: P1
category: broken-reference
judged_by: script
layers: 用户 / 项目 / 项目本地
fixture: rules/fixtures/plugin-enabled-but-missing
---

# plugin-enabled-but-missing — enabledPlugins 里的一行字

**查什么**：`enabledPlugins` 里值为 true 的 `插件@市场`，是否在 `known_marketplaces.json`（或本文件的 `extraKnownMarketplaces`）注册过，以及在 `plugins/installed_plugins.json` 里有安装记录。

**怎么判**：市场没注册报一条；市场在、插件没安装记录再报一条。值为 false 的跳过——那是有意禁用。

**修复**：先 `/plugin marketplace add <市场>`，再 `/plugin install <插件@市场>`。只写 `enabledPlugins` 不会触发安装。

**备注**：对应 affaan-m/ECC#4273 的反面——那个审计工具把**已安装**的插件报成**未安装**，说明「插件状态」最容易靠猜。这里不猜：两个清单文件都读，缺哪个报哪个，证据可复核到具体键。
