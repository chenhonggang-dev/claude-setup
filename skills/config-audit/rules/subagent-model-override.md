---
id: subagent-model-override
title: settings 设了默认模型，但子代理自带的 model 不跟随
severity: P2
category: inert-config
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/subagent-model-override
---

# subagent-model-override — 子代理不继承 settings 的模型

**查什么**：`~/.claude/agents/*.md` 和 `<project>/.claude/agents/*.md` 的 frontmatter `model:`，与 settings 层声明的默认模型（顶层 `model`，其次 `env.ANTHROPIC_MODEL` / `ANTHROPIC_DEFAULT_MODEL`，从项目本地往用户层找）对比。

**怎么判**：settings 有默认模型、agent 也写了自己的 `model`，且两者**模型家族**不同（opus / sonnet / haiku）→ 报 P2。写 `inherit`、`default` 或留空的不报；同家族的别名与完整 id（`sonnet` 与 `claude-sonnet-5-5`）视为一致，不报——同家族内的版本差异（如 #119462 里 5.6 与 5.5）静态看不出来，见备注。

**为什么值得报**：settings 里改模型只影响主会话；agents 里写死 model 的子代理仍跑自己的那个，账单和效果都跟预期不符，而且后台子代理的结果常常没人核对用的是哪个模型。

**修复**：把 agent 的 `model` 改成与 settings 一致，或删掉 `model` 让它跟随；要统一就逐处改，没有「一个开关管全部」的地方。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `subagent-model-override` 必须 PASS。

**备注**：现象来源 claude-code#119462（桌面端选「use sonnet 5.6」后，子代理仍停在 Sonnet 5.5）。另见 #119428：`deniedModels` 只在托管设置里生效，headless `-p` 仍会静默按 `ANTHROPIC_API_KEY` 计费——那条属于托管层语义，见 SKILL.md。
