---
id: local-md-shadowed
title: 只有 CLAUDE.local.md，没有 CLAUDE.md
severity: P1
category: silent-failure
judged_by: script
layers: 项目
fixture: rules/fixtures/local-md-shadowed
---

# local-md-shadowed — 只有 CLAUDE.local.md，没有 CLAUDE.md

**查什么**：存在 CLAUDE.local.md，但既没有 CLAUDE.md 也没有别的共享说明文件。

**怎么判**：个人文件顶替了共享说明的位置，团队规则可能整体缺失。

**修复**：补一个 CLAUDE.md（哪怕内容只有 @AGENTS.md），或删掉 CLAUDE.local.md。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `local-md-shadowed` 必须 PASS。
