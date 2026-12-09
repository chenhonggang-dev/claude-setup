---
id: hook-script-missing
title: hook 脚本不存在
severity: P0
category: broken-reference
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/hook-script-missing
---

# hook-script-missing — hook 脚本不存在

**查什么**：hook 命令的可执行目标（第一个 token，或 `bash/sh/python3 …` 之后那个）解析后是否真实存在。

**怎么判**：解析 `~`、`$CLAUDE_PROJECT_DIR`、`$PWD` 与相对路径；带通配符或未知变量的跳过，标为不可判。

**修复**：hook 失败时默认放行——脚本没了，规则等于没写，而且看起来一切正常。补脚本或删 hook。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `hook-script-missing` 必须 PASS。

**备注**：现象来源：wshobson/agents#870（策略文件路径写错，`evaluate.sh` 打个 warning 就 exit 0，所有工具调用全放行）。
