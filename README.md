# Claude Code 配置快照

本机 Claude Code 的 skill、agent、hook、MCP 与 plugin 配置备份。最近同步 2026-12-24，Claude Code 2.1.356，macOS。

当前状态：**24 个本地 skill、2 个斜杠命令、1 个本地 agent、3 个 hook、2 个 MCP 服务器、1 个插件市场（mattpocock-skills）**。

> 本仓库会整体覆盖旧快照。`settings.json` 中的网关 token 已脱敏为 `<YOUR_GATEWAY_TOKEN>`，其余内容与本机一致。

## 目录结构

```
.
├── CLAUDE.md                     全局指令（回复风格、诊断 vs 执行、编码纪律）
├── settings.json                 ~/.claude/settings.json（token 已脱敏）
├── skills/                       24 个本地 skill（各自含 SKILL.md）
├── commands/config-audit.md      /config-audit 斜杠命令
├── commands/accounts.md          /accounts 斜杠命令（包装 ~/.local/bin/ccacc）
├── agents/comment-sicko.md       本地 agent
├── hooks/                        settings.json 里引用的 3 个脚本
├── docs/harness/claude-code.md   pstack skill 的 Cursor→Claude Code 映射说明
├── mcp/mcp.json                  用户级 MCP 服务器配置
├── mcp/github-mcp-server-launcher.sh
└── plugins/
    ├── installed_plugins.json
    └── known_marketplaces.json
```

## 本地 Skill

| Skill | 用途 | 触发 |
|---|---|---|
| arena | 同一个任务并行做 3 版，按事先写好的评分标准交叉打分，选一版做底，再把落选版本的长处手工移植进来。用于公共接口、核心数据结构这类"做错形状就锁死"的产物。 | 手动 `/arena` |
| benchmark-checklist | 在报告或依据性能测量行动前，审查测量是否可信（限流、调参、上限、错误、可重复性、相关性）。 | 自动 |
| blast-radius | 上线前找出改动在 diff 之外可能破坏什么，并用真实代码证明关键假设。 | 自动 |
| bro | 把上一条消息用大白话复述，去掉术语。 | 手动 `/bro` |
| config-audit | 排查当前项目的 Claude Code 配置：哪些生效、哪些失效、哪些有风险，每条给触发条件、后果和一行修复。45 条规则，分六个维度：文件本身、引用接不接得上、写了会不会生效、会不会被上层顶掉、有没有被动过/改完算不算数、写下来的会不会被执行。含 JSON 非法、键拼错、allow 被 deny 顶掉、ask 在 auto 模式下永不弹窗、hook 脚本缺失/永不触发/从不拦截、env 被 shell 覆盖、企业托管覆盖、云会话与桌面端读另一份配置、MCP 绕过文件规则、配置被工具静默改写（基线漂移）、只有 AGENTS.md 而它不会被读、disableAllHooks 让 hook 静默失效、启用的插件没装、skill 引用的文件断链、skill 没有合法 frontmatter、机器上有多个不同版本的 claude、配置文件比当前会话新、CLAUDE.md 里的禁止规则没有 deny/hook 强制层、同一份 settings 里 model 与 env 模型变量互相矛盾、同一个键在 settings 里写了两遍、下层用 shell 前缀变量绕过托管锁、子代理自带 model 不跟随 settings、技能标了 `context: fork` 后 frontmatter 的 hook 静默不注册、hook 的 `if` 只匹配 Edit 而 Write 能绕过等。规则说明见 `skills/config-audit/rules/`。只读（`--record` 会写基线指纹）。 | 手动 `/config-audit` |
| correct | 找出 agent 在本仓库反复犯的错，用架构/类型/lint 让每个错不可能再犯。 | 自动 |
| create-verification-skill | 读仓库后为项目生成 `.claude/skills/verify-<app>/`：Launch / Doctor / Drive / Evidence / Cleanup / Helpers 六节，加一份 `features/` 功能地图；生成后必须自己跑通一个功能并留下证据才算交付。来源 pstack（已改 Cursor→Claude Code 路径）。 | 手动 `/create-verification-skill` |
| dispatching-parallel-agents | 面对 2 个以上无共享状态的独立任务时并行分派。 | 自动 |
| finishing-a-development-branch | 实现完成、测试通过后，决定如何合并/收尾。 | 自动 |
| how | 讲清一个子系统怎么运行、新代码该放在哪；派只读子代理探一次，产出资深工程师能直接上手的架构说明。 | 手动 `/how` |
| in-your-own-words | 用自己的话复述用户目标、约束与已定决策。 | 手动 `/in-your-own-words` |
| interrogate | 四个对抗方试图打穿一个改动，只有能用实际运行证明的问题才保留；只报告不修改，每个发现给命令、输出、违背了哪条意图。 | 手动 `/interrogate` |
| ketchup | 用大白话和小图示补上用户上条消息以来发生的变化，并列出等待用户处理的事项。 | 手动 `/ketchup` |
| no-comments | 召唤 Comment Sicko，修复被接受的发现，并为声称的约束提供代码化表达。 | 手动 |
| no-prose | 审项目里写给 agent 看的散文（CLAUDE.md、AGENTS.md、`.claude/skills`、架构文档）：能强制的改成类型/lint/测试并删掉原文，剩下的用盲测消融决定留不留。只管项目文件，全局 `~/.claude/` 归 config-audit。来源 pstack（已去掉对 poteto-mode 评测手册的依赖，改接 correct）。 | 手动 `/no-prose` |
| quality-gate | 对本次改动做质量门禁：先跑机器检查拿证据，再判断测试假绿、失败路径、契约与回滚，给 PASS/FAIL/NEED_HUMAN。 | 手动 |
| recall | 开工或接续前重建最近的工作上下文：并行子代理挖自己的会话记录（`~/.claude/projects/<slug>/`）+ 扫共享记录（PR、issue、文档），再对 git/gh 核实，交一份 capsule / threads / problems / next move。来源 pstack（已改 Cursor 会话路径为 Claude Code，去掉 poteto-mode 依赖）。 | 手动 `/recall` |
| receiving-code-review | 收到代码评审意见、实施建议前使用，要求技术严谨。 | 自动 |
| sharpen | 先回答四个问题（顶尖的人会多做什么、从什么原始材料开始、用什么方法、靠什么独立证明结果对），再把需求重写成更深的版本，而不是更大的版本。 | 手动 `/sharpen` |
| show-me-your-work | 为长时间/无人值守的工作保留可审阅的决策轨迹（TSV：决策、原因、证据、结果）。 | 自动 |
| unslop | 去掉写作中的 AI 腔。 | 手动 |
| using-git-worktrees | 开始需要隔离的特性开发或执行实现计划前，确保有独立 worktree。 | 自动 |
| verification-before-completion | 声称"完成/已修复/通过"、提交或建 PR 前，必须跑验证命令并确认输出。 | 自动 |
| why | 回答"为什么这样做/为什么选 Y"、设计理由、回归、复盘、有数据支撑的阈值，给带引用的结论。 | 手动 `/why` |

> 其中 17 个来自 pstack（上游 `cursor/plugins` 的 `harness/pstack`，MIT），已按 Claude Code 改写：路径 `.cursor/` → `.claude/`，会话记录用 `~/.claude/projects/<slug>/<session>.jsonl`，去掉对未安装的 `poteto-mode` / `principle-encode-lessons-in-structure` 的依赖，改接本机的 `correct`、`unslop`、`quality-gate`。上游 2026-12-04 之后的改动需要手工再对一次，拷贝不会自动更新。

## 本地 Agent

| Agent | 说明 |
|---|---|
| comment-sicko | 极端反注释的审查者：删除叙述性注释、被注释掉的死代码、绕过式说明，只保留法律头、外部依赖强制的非显然行为、`// prettier-ignore`、公开 API 契约文档、解释约束的 issue/RFC 链接。 |

## 斜杠命令

| 命令 | 文件 | 作用 |
|---|---|---|
| `/config-audit` | `commands/config-audit.md` | 触发 `config-audit` skill，对当前目录做一次只读的 Claude 配置体检，在终端打印 `结论: 安全 / 有风险 / 需人工`。 |
| `/accounts` | `commands/accounts.md` | 包装 `~/.local/bin/ccacc`：列出、切换、增删 Claude Code 的账号档位。`add`/`use`/`rm` 需要你在终端里自己跑，不在会话内执行。 |

`config-audit` skill 结构：`SKILL.md`（判定流程与输出格式）、`reference/precedence.md`（配置层级优先级）、`scripts/audit.py`（纯标准库的确定性检查）、`rules/`（45 条规则，每条带最小坏配置 fixture）、`rules/fixtures/`（规则自测样例）。

## Hook

在 `settings.json` 的 `hooks` 中注册：

| 脚本 | 事件 | 作用 |
|---|---|---|
| `hooks/block-dangerous-git.sh` | PreToolUse (Bash) | 拦截危险 git 命令。 |
| `hooks/pre-commit-check.sh` | PreToolUse (Bash) | `git commit` 前在目标仓库跑类型检查与测试，失败则拦下；仓库自带 husky 时交给它。 |
| `hooks/claude-notify.sh` | Stop / Notification | macOS 横幅 + 提示音（桌面 App 通知已关，这是唯一通知路径）。 |

## MCP 服务器

用户级配置在 `mcp/mcp.json`：

| 名称 | 类型 | 命令 | 说明 |
|---|---|---|---|
| chrome-devtools | stdio | `npx -y chrome-devtools-mcp@latest --no-usage-statistics` | Chrome DevTools MCP。 |
| github | stdio | `bash ~/.local/bin/github-mcp-server-launcher.sh` | GitHub MCP；启动脚本运行时从 `gh auth token` 取 token，仓库内不含任何密钥。 |

> 本机命令路径是绝对路径（`/Users/chenhonggang/...`），换机器时改成自己的路径。

## 插件

| 插件 | 版本 | 市场 | 来源 |
|---|---|---|---|
| mattpocock-skills | 1.3.2 | mattpocock | [mattpocock/skills](https://github.com/mattpocock/skills) |

`plugins/installed_plugins.json` 记录了安装信息。本机 `plugins/cache` 目前为空，若插件未生效，重新安装：

```bash
/plugin marketplace add mattpocock/skills
/plugin install mattpocock-skills@mattpocock
```

## settings.json 要点

- 模型走本机 magpie 网关（`ANTHROPIC_BASE_URL=http://127.0.0.1:3425`），token 已脱敏。
- `env`：1M 上下文、384K 输出、`ENABLE_TOOL_SEARCH=1`。
- `modelPicker`：4 个 routing group 选项。
- `hooks`：见上表。
- `extraKnownMarketplaces` / `enabledPlugins`：mattpocock。

## 恢复到另一台机器

```bash
git clone https://github.com/chenhonggang-dev/claude-setup.git
cd claude-setup
mkdir -p ~/.claude/{skills,commands,agents,hooks,docs}
cp -R skills/* ~/.claude/skills/
cp commands/* ~/.claude/commands/
cp agents/* ~/.claude/agents/
cp hooks/* ~/.claude/hooks/ && chmod +x ~/.claude/hooks/*.sh
cp -R docs/* ~/.claude/docs/
cp CLAUDE.md ~/.claude/CLAUDE.md
# 合并前先备份现有的 settings.json
cp ~/.claude/settings.json ~/.claude/settings.json.bak 2>/dev/null
cp settings.json ~/.claude/settings.json   # 记得把 <YOUR_GATEWAY_TOKEN> 换成真实值
# MCP：把 mcp/mcp.json 的 mcpServers 合并进 ~/.claude.json 的 mcpServers
cp mcp/github-mcp-server-launcher.sh ~/.local/bin/ && chmod +x ~/.local/bin/github-mcp-server-launcher.sh
```

全局指令文件 `CLAUDE.md`（证据优先、结论先行、诊断不动手、Python 走 `uv run`）见仓库根目录。
