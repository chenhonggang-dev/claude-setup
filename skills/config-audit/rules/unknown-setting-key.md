---
id: unknown-setting-key
title: 不认识的配置键
severity: P2
category: silent-failure
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/unknown-setting-key
---

# unknown-setting-key — 不认识的配置键

**查什么**：settings 顶层与 `permissions` 里出现的、不在已知键表中的键。

**怎么判**：可能是新版本新增的键（误报），也可能是写法根本不对（比如把 `mcpServers` 放进 settings.json）。只报不判，交给人确认。

**修复**：查当前版本文档；不支持就删掉，避免误以为它生效。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `unknown-setting-key` 必须 PASS。

**备注**：备注：已知键表写在 audit.py 的 `SETTINGS_KEYS`，版本升级后要跟着更新，否则会误报。
