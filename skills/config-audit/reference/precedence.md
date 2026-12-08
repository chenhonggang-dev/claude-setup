# 层级优先级（判定依据）

判定「谁生效、谁被盖住」时按这份顺序。改写自 Claude Code 2.1.x 的实际行为，不是官方文档摘抄；行为变了就改这里。

## 设置文件

从低到高：

1. `~/.claude/settings.json`（用户级）
2. `<项目>/.claude/settings.json`（项目级，可提交）
3. `<项目>/.claude/settings.local.json`（本地级，通常 gitignore）
4. 命令行 `--settings`

- **同名 key**：高层覆盖低层，低层那份完全不生效，且不会提示。
- **hooks**：合并，不是覆盖。每一层新增的 hook 都会执行。
- **permissions.allow / deny**：合并取并集。

## 说明文件

1. `~/.claude/CLAUDE.md` 始终加载。
2. 项目里的 `CLAUDE.md` 从 cwd 向上逐级加载。
3. `AGENTS.md` 是兜底：只有在整条路径上没有任何 `CLAUDE.md` **和** `CLAUDE.local.md` 时才加载。
4. `CLAUDE.local.md` 存在即视为「本项目有 CLAUDE.md」，会让 `AGENTS.md` 整体失效。

## 技能

加载来源：项目 `.claude/skills` → 用户 `~/.claude/skills` → 插件（manifest 的 `skills` 列表 + 插件目录）。

- 同名技能：靠解析顺序决定，**不保证**哪一份胜出——这是要报 P1 的原因。
- 插件目录里存在但 manifest 没列出的技能：是否加载取决于实现，不能假定生效。

## MCP 服务器

- 全局：`~/.claude.json` 的 `mcpServers`
- 项目：`<项目>/.mcp.json`，以及 `~/.claude.json` 里 `projects[<路径>].mcpServers`

同名时项目级生效，全局那份不生效且无提示。

## 项目条目

`~/.claude.json` → `projects` 的 key 是绝对路径。路径不存在时条目不会自动消失，只会在下次用到时静默失败。
