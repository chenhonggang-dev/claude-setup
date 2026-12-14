---
id: skill-frontmatter-invalid
title: 技能没有合法 frontmatter
severity: P1
category: silent-failure
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/skill-frontmatter-invalid
---

# skill-frontmatter-invalid — 技能没有合法 frontmatter

**查什么**：用户级与项目级技能目录里的 `SKILL.md`，开头是否有 `---` 包起来的 YAML frontmatter，且含非空的 `name` 与 `description`；`name` 是否与目录名一致。

**怎么判**：只读文件头 8 KB。没有 frontmatter → P1；有但缺 name 或 description → P1；两者都在但与目录名不一致 → P2（按哪个名字调用不确定）。

**修复**：补 frontmatter，`name` 用目录名，`description` 写一句「什么时候用它」。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `skill-frontmatter-invalid` 必须 PASS。

**备注**：现象来源：wshobson/agents#847（19 个 skill 的示例跑不通、规则和自身示例矛盾）——技能文件在磁盘上不等于技能可用。插件层的 SKILL.md 属于上游，不检查。
