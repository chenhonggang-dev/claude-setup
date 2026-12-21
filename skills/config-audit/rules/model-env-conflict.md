---
id: model-env-conflict
title: 同一份 settings 里模型来源互相矛盾
severity: P1
category: override-conflict
judged_by: script
layers: 用户 / 项目 / 项目本地
fixture: rules/fixtures/model-env-conflict
---

# model-env-conflict — 同一份 settings 里模型来源互相矛盾

**查什么**：每份 settings 里的三个默认模型来源：顶层 `model`、`env.ANTHROPIC_MODEL`、`env.ANTHROPIC_DEFAULT_MODEL`（后者是新会话起始模型，`/model` 选择仍可覆盖）。

**怎么判**：同一份文件里出现两个及以上来源，且去掉空白、忽略大小写后取值不全相同 → 报 P1。只比字符串，不做别名等价判断（`opus` 与 `claude-opus-4-5` 也算不一致，因为不能确定两者指向同一版本）。跨文件的冲突由其它覆盖规则负责。

**修复**：只保留一处，推荐只留顶层 `model`，删掉 env 里的模型变量；改完在会话里用 `/status` 看当前模型。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `model-env-conflict` 必须 PASS。

**备注**：现象来源：cc-switch#10856（用户以为在用 6.3 astra，实际是 6-luna 在应答；界面模型列是归因值——优先取上游响应里的 model，拿不到才回退到请求模型）。`/status` 只能证明配置指向谁，要证明实际由谁应答得看上游响应里的 model 字段。
