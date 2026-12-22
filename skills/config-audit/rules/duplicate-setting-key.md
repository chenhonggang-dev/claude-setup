---
id: duplicate-setting-key
title: settings 里同一个键写了两遍，前面那份被静默丢弃
severity: P1
category: silent-failure
judged_by: script
layers: 用户 / 项目 / 项目本地 / 托管
fixture: rules/fixtures/duplicate-setting-key
---

# duplicate-setting-key — settings 里同一个键写了两遍

**查什么**：所有 settings 文件（三层 + 托管 + `~/.claude.json`）里重复出现的键，嵌套对象里的也算（`env.ANTHROPIC_MODEL` 写两次同样会丢前面的）。

**怎么判**：用 `json.load(..., object_pairs_hook=...)` 按出现顺序记录重复键，只报解析成功的文件——语法错误由 `invalid-settings-json` 负责，不重复报。

**为什么是 P1**：JSON 解析只保留最后一个同名键，写在前面的那份不报错、不警告地消失。用户看到文件里「明明配了」，运行时的值却是另一个，这类问题靠读文件完全看不出来。

**修复**：删掉重复的旧值只留一份。工具改配置时常见的成因是「往文件里追加一段」而不是「替换原值」；改完重跑 audit 确认这条消失（`json.tool`、`jq` 都不报重复键，别拿它们当验证）。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `duplicate-setting-key` 必须 PASS。

**备注**：现象来源 cc-switch#10838（切配置时往 TOML 里追加重复键）、cc-switch#10853（同步过来的键被忽略只留一条 warning）。Claude Code 的 settings 也是同一类解析语义。
