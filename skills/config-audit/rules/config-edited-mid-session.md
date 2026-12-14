---
id: config-edited-mid-session
title: 配置文件比当前会话新
severity: P2
category: drift
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/config-edited-mid-session
---

# config-edited-mid-session — 配置文件比当前会话新

**查什么**：用户级 / 项目级 settings、项目 `CLAUDE.md`、`AGENTS.md` 的修改时间，与 `ps -axo lstart=,command=` 里 Claude Code 进程的启动时间。

**怎么判**：文件修改时间晚于最早一个 claude 进程的启动时间、且在最近 24 小时内 → 报 P2。只陈述「文件比会话新」这一事实，**不判断**改动有没有生效——能不能立刻生效取决于配置项（hooks/env/model 各不相同）。

**修复**：要确认改动是否已进入当前会话，用 `/status` 看生效值，或开新会话重测；别在同一会话里下「没修好」的结论。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `config-edited-mid-session` 必须 PASS（fixture 用 `CONFIG_AUDIT_PS_FILE` 提供固定 ps 输出）。

**备注**：现象来源：cc-switch#10540（每次改配置都要手动杀进程重启，用户只好要一个「结束并重启」按钮）、claude-code#116941（SessionStart hook 跑了，输出却没被模型采纳）——「改完到底生效了吗」是个没人回答的问题，这条规则只负责把「什么时候改的、会话什么时候起的」摆出来。
