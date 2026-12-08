---
id: settings-backup-pileup
title: settings 备份堆积
severity: P2
category: redundant
judged_by: script
layers: 用户
fixture: rules/fixtures/settings-backup-pileup
---

# settings-backup-pileup — settings 备份堆积

**查什么**：~/.claude 下 settings.json 的历史备份超过 5 个。

**怎么判**：备份是整文件快照，没法回答到底哪个键被谁改了。

**修复**：保留最近 2 个；以后改配置前先做键级 diff。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `settings-backup-pileup` 必须 PASS。
