---
id: hook-never-blocks
title: PreToolUse hook 没有任何拦截路径
severity: P2
category: inert-config
judged_by: script
layers: 用户 / 项目 / 项目本地
fixture: rules/fixtures/hook-never-blocks
---

# hook-never-blocks — hook 在跑，但永远不会拦

**查什么**：`PreToolUse` 事件下 `type: command` 的 hook，脚本存在时，源码里有没有任何拦截路径。

**怎么判**：只认真正的阻断手段——`exit 2`，或输出里出现 `permissionDecision` / `deny` / `block`。全部没有就报。非 PreToolUse 事件不判（Stop、Notification 这类本来就不拦命令）。脚本读不到或不存在时跳过（后者由 `hook-script-missing` 负责）。

**修复**：如果它只是记录/通知用，改成合适的事件，或者接受它不拦；如果是想拦命令，补上 `exit 2` 或返回 `permissionDecision: deny`，然后实际执行一次被拦命令验证。

**备注**：Claude Code 的 hook 只有「退出码 2」和「显式 deny 输出」两种阻断方式，其他退出码一律放行，这是 fail-open 设计的必然结果。wshobson/agents#870 就是这个形态：策略脚本路径写错，`evaluate.sh` 打个 warning 就 `exit 0`，所有工具调用全放行。这条把「hook 存在」和「hook 会拦」拆开，只证明前者不算数。
