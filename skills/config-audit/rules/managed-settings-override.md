---
id: managed-settings-override
title: 企业托管配置覆盖
severity: P1
category: override-conflict
judged_by: script
layers: 用户
fixture: rules/fixtures/managed-settings-override
---

# managed-settings-override — 企业托管配置覆盖

**查什么**：本机是否存在企业托管 settings 文件（macOS `/Library/Application Support/ClaudeCode/managed-settings.json`、Linux `/etc/claude-code/`、Windows `ProgramData\ClaudeCode\`；可用 `CLAUDE_MANAGED_SETTINGS` 指向测试文件）。

**怎么判**：只报与用户级 settings 同名但值不同的键。托管层优先级最高，且界面上不会提示「你这条被覆盖了」。

**修复**：改托管文件（需要管理员），或删掉本机这边无效的重复项，避免长期误解。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `managed-settings-override` 必须 PASS。

**备注**：现象来源：同 cc-switch#10362 的跨层级覆盖；企业环境里这是「我明明关了」的常见原因。
