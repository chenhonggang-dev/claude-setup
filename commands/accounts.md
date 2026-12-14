---
description: 查看 Claude Code 账号档案、当前账号和各账号下的会话记录
argument-hint: [list | current | sessions <档案> | add <档案> | use <档案>]
---

用户参数：$ARGUMENTS

运行 `ccacc ${ARGUMENTS:-list}`，把输出整理成简洁的中文表格回答。

规则：
- list / current / sessions 是只读的，直接执行。
- add / use / rm 会改本机状态或另起进程：不要在这个会话里执行，只把命令原文给用户，让他自己在终端里跑。
- 用户说要"切换账号"时，明确告诉他：当前这个会话改不了账号（配置目录和凭证在进程启动时就定了），要新开一个进程 —— `ccacc use <档案>`。
- 不要编造档案名、会话数或登录状态，一切以命令输出为准。
