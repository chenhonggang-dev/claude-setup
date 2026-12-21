---
id: prose-guardrail-unenforced
title: CLAUDE.md 里的禁止规则没有强制层
severity: P2
category: inert-config
judged_by: script
layers: 用户 / 项目说明文件 + 所有 settings 层
fixture: rules/fixtures/prose-guardrail-unenforced
---

# prose-guardrail-unenforced — CLAUDE.md 里的禁止规则没有强制层

**查什么**：`~/.claude/CLAUDE.md`、项目 `CLAUDE.md` / `.claude/CLAUDE.md` / `CLAUDE.local.md`（写成 `@AGENTS.md` 指针时顺着看 `AGENTS.md`）里，同一行同时带禁止措辞（不要/禁止/严禁/never/do not…）和具体动作（git push、heredoc、删除、提交、.env、密钥…）的句子；以及所有 settings 层 + 托管配置里有没有非空的 `permissions.deny` 或任意 `PreToolUse` hook。

**怎么判**：至少有 1 条这样的句子，且 deny 为 0、PreToolUse hook 为 0 → 每个这样的说明文件报一条 P2。只证明「没有硬拦」，不判断某条规则一定会被违反；allow、ask 都不算强制层（auto 模式下 ask 不弹窗）。

**修复**：必须拦住的动作同时写进 `permissions.deny`（如 `Bash(git push:*)`、`Edit(.env)`）或加 PreToolUse 拦截 hook；风格类提示留在 CLAUDE.md 即可。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `prose-guardrail-unenforced` 必须 PASS。

**备注**：现象来源：claude-code#86153（用户明确说「不要用 heredoc」，Claude 仍间歇性尝试用 heredoc 改文件）、claude-code#119097（项目规则文件里写着共享 CARGO_TARGET_DIR 方案已试过并放弃，模型没读规则就先推荐）。说明文件里的「不要」是给模型的提示，不是执行机制。
