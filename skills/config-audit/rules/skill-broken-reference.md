---
id: skill-broken-reference
title: SKILL.md 引用了不存在的文件
severity: P2
category: broken-reference
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/skill-broken-reference
---

# skill-broken-reference — 照着 skill 做会失败

**查什么**：本地技能的 `SKILL.md` 里，反引号包裹的 `scripts/…`、`rules/…`、`reference/…`、`assets/…`、`docs/…` 路径，是否真实存在于该技能目录下。

**怎么判**：只认带这几个目录前缀的具体路径；含 `<`、`*`、`{` 等占位符或通配符的跳过（它们本就不是字面路径）。只扫用户级与项目级技能，插件技能属于上游，不在这里报。

**修复**：补上文件或改掉引用路径。skill 是给人照着执行的，路径断了，使用者会以为是自己的环境问题。

**备注**：现象来源 wshobson/agents#847——19 个 skill 里示例跑不通、规则和自身示例矛盾、跨文件取值不一致。配置漂移最贵的部分不是缺文件，是同一份规则在不同文件里说了两套话；这条先兜住最硬的一种：引用的文件根本不存在。
