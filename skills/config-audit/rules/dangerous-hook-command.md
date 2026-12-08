---
id: dangerous-hook-command
title: hook 里有破坏性命令
severity: P1
category: dangerous-permission
judged_by: script
layers: 用户 / 项目
fixture: rules/fixtures/dangerous-hook-command
---

# dangerous-hook-command — hook 里有破坏性命令

**查什么**：`settings.json` / `settings.local.json` 的 hooks 里，命令文本含 `rm -r` / `rm -rf`、`git reset --hard`、`curl … | sh`、`wget … | bash`、写 `/dev/` 这类操作。

**怎么判**：只匹配命令文本，不执行。命中的一律列出，由人确认是否有意为之。

**修复**：确认意图；限定到具体路径；补 `timeout`；无法确认就删掉这条 hook。

**验证**：`python3 -I scripts/audit.py --selftest` 里 `dangerous-hook-command` 必须 PASS。

**备注**：正则只能抓已知形态，语义判断（例如"这个脚本会不会删库"）交给模型在 SKILL.md 第 2 步补。
