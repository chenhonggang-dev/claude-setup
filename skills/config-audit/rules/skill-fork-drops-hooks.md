---
id: skill-fork-drops-hooks
title: 技能标了 context: fork，frontmatter 的 hooks 静默不注册
severity: P1
category: silent-failure
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/skill-fork-drops-hooks
---

# skill-fork-drops-hooks — fork 技能上的 hook 是摆设

**查什么**：`~/.claude/skills/*/SKILL.md` 和 `<project>/.claude/skills/*/SKILL.md` 的 frontmatter：是否同时有顶层 `context: fork` 和顶层 `hooks:`。插件里的技能属于上游，不查。

**怎么判**：两者同时出现 → 报 P1。只写了其中一个的不报——`hooks` 单独存在时正常注册（见 `hook-never-blocks` 等规则），`context: fork` 本身也没问题。

**为什么值得报**：官方 hooks 文档的示例（`secure-operations`，「带安全校验的操作」）就是把 `PreToolUse` hook 写在技能 frontmatter 里当护栏。一旦加上 `context: fork`，这段 hook 在 fork 执行时根本不进 hook 注册表——工具调用直接放行，输出和 debug 日志里都没有任何提示，跑完看起来还成功。这正是「写下来 ≠ 生效」里最危险的一类：以为有护栏，其实没有。

**修复**：去掉 `context: fork`，或把 hook 挪到 `settings.json` / 插件 `hooks.json`（那里的 hook 不受技能执行方式影响）；确实需要 fork 又想留护栏，只能把校验写进技能自己的脚本文本里，靠模型执行——那就退化成「未判定」。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `skill-fork-drops-hooks` 必须 PASS；改完后用一次本该被拦的命令实测：hook 改对了会拦，没改会放行。

**备注**：现象来源 claude-code#120102（2.1.357 复现，open）：同一 `PreToolUse` hook 去掉 `context: fork` 会拦、加上就静默不注册；#40630 是 2.1.87 上的同类旧报告。这条规则只判断「两个键同时存在」，不判断该版本是否已修好——如果某天上游修复，这条会变成提示而不是问题，按备注里的版本核对。
