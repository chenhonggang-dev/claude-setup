---
id: invalid-settings-json
title: settings 不是合法 JSON
severity: P0
category: silent-failure
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/invalid-settings-json
---

# invalid-settings-json — settings 不是合法 JSON

**查什么**：settings.json / settings.local.json 能否被解析。Claude Code 只接受严格 JSON。

**怎么判**：文件里出现 `//` 注释、尾逗号、单引号、BOM 时，整份文件被忽略，里面所有配置都不生效，没有任何警告。顶层不是对象（比如写成数组）同样按整份失效处理。

**修复**：去掉非标准写法；把编辑器切换成 JSON 校验模式后重新保存。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `invalid-settings-json` 必须 PASS。

**备注**：现象来源：用户「明明配了却没生效」最常见的根因之一。
