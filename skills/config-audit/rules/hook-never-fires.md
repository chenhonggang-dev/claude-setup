---
id: hook-never-fires
title: hook 永远不触发
severity: P1
category: silent-failure
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/hook-never-fires
---

# hook-never-fires — hook 永远不触发

**查什么**：hooks 里的事件名是否是已知事件；matcher 是否是正确的工具名（区分大小写）。

**怎么判**：事件名写错（`PreTooluse`）、matcher 大小写错（`bash`）、matcher 用了不存在的工具名时，这段 hook 不会被调度；配置看起来完全正常。

**修复**：改成正确的事件名或工具名；正则形态的 matcher 不做检查。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `hook-never-fires` 必须 PASS。

**备注**：现象来源：claude-code#105099 一类「hook 配了但没拦住」，静态可查的一半。
