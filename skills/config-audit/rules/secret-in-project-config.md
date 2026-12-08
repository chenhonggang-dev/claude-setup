---
id: secret-in-project-config
title: 项目配置里有明文密钥
severity: P0
category: secret-exposure
judged_by: script
layers: 项目
fixture: rules/fixtures/secret-in-project-config
---

# secret-in-project-config — 项目配置里有明文密钥

**查什么**：项目级 settings.json / .mcp.json 里出现 token、apiKey、secret、password、authorization 字段，或形如 sk-、ghp_、xox- 的值。

**怎么判**：正则命中即报。local 文件（gitignore 的）风险低于可提交的 settings.json 与 .mcp.json。

**修复**：移到用户级配置或环境变量；确实要留，必须先确认文件在 .gitignore 里。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `secret-in-project-config` 必须 PASS。
