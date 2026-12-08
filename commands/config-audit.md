---
description: 检查当前项目 Claude 配置哪些生效、哪些失效、哪些有风险（只读）
---

对当前目录做一次 Claude 配置体检。

严格按 `~/.claude/skills/config-audit/SKILL.md` 执行：

1. 先跑 `python3 -I ~/.claude/skills/config-audit/scripts/audit.py --project "$(pwd)" --json`
2. 再补语义检查（权限过宽、hook 风险、说明文件矛盾、引用过期、env 与版本不符）
3. 按固定格式在终端打印：结论 → 生效快照 → P0 → P1 → P2 → 未判定 → 元信息

只读：不要修改任何配置、不要清理备份或技能副本。密钥一律打码。
