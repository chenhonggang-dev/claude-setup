---
id: stale-project-entry
title: 项目条目指向不存在的目录
severity: P2
category: stale-reference
judged_by: script
layers: 全局
fixture: rules/fixtures/stale-project-entry
---

# stale-project-entry — 项目条目指向不存在的目录

**查什么**：~/.claude.json 的 projects 里的路径已经不存在。

**怎么判**：常见于删掉的仓库、已清理的 worktree。

**修复**：从 projects 里删掉这条；claude purge 也能清。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `stale-project-entry` 必须 PASS。
