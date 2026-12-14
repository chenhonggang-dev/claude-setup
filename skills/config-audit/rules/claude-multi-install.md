---
id: claude-multi-install
title: 机器上有多个不同版本的 claude
severity: P2
category: drift
judged_by: script
layers: 用户
fixture: rules/fixtures/claude-multi-install
---

# claude-multi-install — 机器上有多个不同版本的 claude

**查什么**：PATH 解析到的 `claude`，加上 `~/.claude/local/claude`、`~/.npm-global/bin/claude`、`/opt/homebrew/bin/claude`、`/usr/local/bin/claude`、`/usr/bin/claude` 中实际存在的可执行文件，逐个跑 `--version`（6 秒超时，失败跳过）。

**怎么判**：存在 ≥2 个路径且版本字符串不同才报。快照里始终列出找到的全部安装与版本，即使只有一份。

**修复**：统一到一个入口（PATH 里只留一个），或升级落后的那份。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `claude-multi-install` 必须 PASS。

**备注**：现象来源：claude-code#84823（桌面版内嵌 CLI 的版本看不见、比 npm 落后多少只能翻日志）。桌面版 `app.asar` 里的内嵌 CLI 没有可靠落盘路径，不纳入检查——宁可少报。
