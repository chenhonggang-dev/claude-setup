---
id: settings-mutated-since-baseline
title: 配置被改过（与基线指纹不一致）
severity: P1
category: drift
judged_by: script
layers: 用户 / 项目 / 项目本地
fixture: rules/fixtures/settings-mutated-since-baseline
---

# settings-mutated-since-baseline — 配置在你不知情时被改了

**查什么**：`~/.claude/.config-audit-baseline.json` 里记录的每个 settings 文件的顶层键集合与内容指纹，和现在是否一致。

**怎么判**：键有增删就报增删；键没变但内容指纹变了，报「值被改过」。基线文件不存在时这条不报——没有基线就无从比较。

**怎么建立基线**：`python3 -I scripts/audit.py --record`，改完配置、确认是自己改的之后跑一次。

**修复**：先确认改动是你自己做的。不是的话，说明有工具在往你的 settings.json 里写东西（典型是会话自己加回权限规则），需要查是什么在写。

**备注**：现象来源 anthropics/claude-code#114737。桌面端会静默往全局 `~/.claude/settings.json` 加 `permissions.deny` 规则，不通知、不确认；用户手动删掉后还会再回来 3–4 次。会话历史里看不到这次写入，所以「配置怎么又变了」只能靠基线比对发现。这条也是 agentdrift 的核心检查：从「文件长什么样」升级到「文件相对上次变成了什么」。
