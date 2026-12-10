---
id: file-rules-miss-mcp-tools
title: 文件工具的 deny/ask 规则管不到 MCP 工具
severity: P2
category: inert-config
judged_by: script
layers: 用户 / 项目 / 项目本地
fixture: rules/fixtures/file-rules-miss-mcp-tools
---

# file-rules-miss-mcp-tools — deny 写得对，但 MCP 能绕过去

**查什么**：`permissions.deny` / `permissions.ask` 里是否含按路径的 `Read(...)` / `Edit(...)` / `Write(...)` / `MultiEdit(...)` 规则，同时是否配置了任意 MCP 服务器。

**怎么判**：两者同时成立就报。规则目标里含 `.env`、`.ssh`、`id_rsa`、`credential`、`secret`、`.pem` 这类敏感字样时升为 P1。

**修复**：这些规则只作用于 Claude 内置文件工具，对 MCP 工具无效。要真正挡住，得限制 MCP 服务器自己的允许目录（例如 filesystem 服务器的启动参数），或停用不需要的文件类 MCP。别把 deny 当唯一防线。

**备注**：现象来源 anthropics/claude-code#112787。官方文档只说「Read 和 Edit 规则覆盖内置文件工具」「`blockWritesOutsideWorkingDirectories` 不限制 shell 命令、MCP 工具或 hook 跑的程序」，读者极易理解成全局生效。同理，托管层的 deny 也管不到 MCP。
