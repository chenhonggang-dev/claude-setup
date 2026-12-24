---
id: hook-if-edit-only
title: hook 的 if 只匹配 Edit(路径)，换成 Write 写同一文件就绕过
severity: P1
category: silent-failure
judged_by: script
layers: 用户 / 项目（settings.json / settings.local.json）
fixture: rules/fixtures/hook-if-edit-only
---

# hook-if-edit-only — 只挡住 Edit 的护栏

**查什么**：用户级与项目级 settings 里的 `hooks.PreToolUse`：每条 hook 的 `if` 字段以 `Edit(` 开头，且它所在分组的 `matcher` 为空、为 `*`、或者同时列了 `Write` / `NotebookEdit`。

**怎么判**：两条同时成立就报 P1——`if` 只认 Edit 路径规则，而 matcher 表明这条 hook 本来也要管写文件。matcher 只写 `Edit` 的不报（作者本来只打算管 Edit）。

**为什么值得报**：hook 文档说 `if` 用权限规则语法，而权限文档写着「`Edit` 规则作用于所有写文件的工具」。照这个理解，`if: "Edit(<路径>)"` 应该把 Write 也管住；但实际上 `if` 不匹配 Write，也不匹配 NotebookEdit——同一个文件改用 Write 写，hook 不触发，文件被创建，护栏形同虚设。配置看起来严丝合缝，绕过一个工具名就穿过去了。

**修复**：把 `if` 写成同时覆盖写工具的形式（`Edit(<路径>)|Write(<路径>)`），或去掉 `if`、在 hook 脚本里自己按工具名和路径判断。改完必须用 Write 实测一次能否被拦——只看 Edit 被拦不算验证。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `hook-if-edit-only` 必须 PASS。

**备注**：现象来源 claude-code#116910（open，2.1.x）：`if: "Edit(//work/canary/**)"` 下 Write 创建文件成功，删掉 `if` 同样的调用被拦；同报告还列出另外四处「限制只在一个路径上成立」的情况，那些属于运行时行为，静态判不了，见「未判定」。
