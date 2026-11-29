# Claude Code 技能与 MCP 清单

本机 Claude Code 配置快照，记录当前安装的插件、技能、agents 与 MCP 服务器的来源。导出日期 2026-11-29，Claude Code 2.1.330，macOS。

共安装 30 个插件（29 个启用，claude-mem 已禁用），启用插件提供 101 个技能、31 个 agent；另有 11 个本地技能和 3 个本地 agent。MCP 共 3 个 stdio 服务器，另有 2 个由插件自带（context-mode 启用，claude-mem 禁用）。

## 插件与技能

| 插件 | 版本 | 状态 | 内容 | 来源 |
|---|---|---|---|---|
| superpowers | 7.0.2 | 启用 | 15 个技能：brainstorming, diagnosing-superpowers, dispatching-parallel-agents, executing-plans, finishing-a-development-branch, receiving-code-review, requesting-code-review, subagent-driven-development, systematic-debugging, test-driven-development, using-git-worktrees, using-superpowers, verification-before-completion, writing-plans, writing-skills；1 个 SessionStart hook | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) |
| caveman | 2.7.0 | 启用 | 17 个技能：caveman, cavecrew, caveman-commit, caveman-compress, caveman-discover, caveman-evidence-review, caveman-explore, caveman-help, caveman-init, caveman-learn, caveman-manage, caveman-optimize, caveman-setup, caveman-stats, lean-build, safe-refactor, surgical-patch；3 个 agent：cavecrew-builder, cavecrew-investigator, cavecrew-reviewer；2 个 hook：SessionStart, UserPromptSubmit | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) |
| mattpocock-skills | 1.3.1 | 启用 | 24 个技能：ask-matt, codebase-design, domain-modeling, grill-me, grill-with-docs, grilling, handoff, implement, implement-spec, improve-codebase-architecture, pr, prototype, research, retro, setup-matt-pocock-skills, teach, to-questionnaire, to-spec, to-tickets, triage, wait-what, wayfinder, wizard, writing-for-agents | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official)（上游 [mattpocock/skills](https://github.com/mattpocock/skills)） |
| claude-security | 0.13.1 | 启用 | 6 个技能：attack-surface-analysis, ci-review, claude-security, hosted, install-cli, threat-model；17 个 agent（scan-*、patch-*、attack-surface-*、explore 等）；5 个 hook | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) |
| dev-skills | 1.0.0 | 启用 | 12 个技能：ai-regression-testing, api-and-interface-design, context-budget, contract-first, database-migrations, e2e-testing, error-handling, frontend-ui-engineering, observability-and-instrumentation, performance-optimization, regex-vs-llm-structured-text, security-and-hardening | 本地目录 marketplace `dev-skills-local`，无上游仓库 |
| static-analysis | 1.5.1 | 启用 | 3 个技能：codeql, sarif-parsing, semgrep | [trailofbits/skills](https://github.com/trailofbits/skills) |
| differential-review | 1.1.4 | 启用 | 2 个技能：diff-review, differential-review；1 个 agent：adversarial-modeler | [trailofbits/skills](https://github.com/trailofbits/skills) |
| cicd-skills | 1.0.0 | 启用 | 2 个技能：ci-cd-pipeline, gh-fix-ci | 本地目录 marketplace `cicd-skills-local`，无上游仓库 |
| ralph-loop | 1.0.1 | 启用 | 3 个技能：ralph-loop, cancel-ralph, help；1 个 Stop hook | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) |
| context-mode | 2.1.8 | 启用 | 3 个技能：ctx-doctor, ctx-stats, ctx-upgrade；4 个 hook；自带 MCP 服务器 `context-mode` | [mksglu/context-mode](https://github.com/mksglu/context-mode) |
| audit-context-building | 2.0.2 | 启用 | 1 个技能：audit-context-building；1 个 agent：function-analyzer | [trailofbits/skills](https://github.com/trailofbits/skills) |
| code-review | 1.0.1 | 启用 | 1 个技能：code-review | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) |
| insecure-defaults | 2.0.3 | 启用 | 1 个技能：audit | [trailofbits/skills](https://github.com/trailofbits/skills) |
| modern-python | 1.6.2 | 启用 | 1 个技能：modern-python；1 个 SessionStart hook | [trailofbits/skills](https://github.com/trailofbits/skills) |
| mutation-testing | 1.9.2 | 启用 | 1 个技能：mutation-testing | [trailofbits/skills](https://github.com/trailofbits/skills) |
| property-based-testing | 1.2.2 | 启用 | 1 个技能：property-based-testing | [trailofbits/skills](https://github.com/trailofbits/skills) |
| pr-review-toolkit | 1.0.1 | 启用 | 1 个技能：review-pr；6 个 agent：code-reviewer, code-simplifier, comment-analyzer, pr-test-analyzer, silent-failure-hunter, type-design-analyzer | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) |
| sharp-edges | 1.1.3 | 启用 | 1 个技能：sharp-edges；1 个 agent：sharp-edges-analyzer | [trailofbits/skills](https://github.com/trailofbits/skills) |
| skill-creator | 0fbfda5a91f4 | 启用 | 1 个技能：skill-creator | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) |
| slide-maker | 5.8.0 | 启用 | 1 个技能：slide-maker | [addsumtech/slides_maker](https://github.com/addsumtech/slides_maker) |
| spec-to-code-compliance | 2.0.2 | 启用 | 1 个技能：spec-to-code-compliance；1 个 agent：spec-compliance-checker | [trailofbits/skills](https://github.com/trailofbits/skills) |
| supply-chain-risk-auditor | 2.0.4 | 启用 | 1 个技能：supply-chain-risk-auditor | [trailofbits/skills](https://github.com/trailofbits/skills) |
| anthropic-dev-skills | 1.0.0 | 启用 | 1 个技能：mcp-builder | 本地目录 marketplace `anthropic-skills-local`，无上游仓库 |
| andrej-karpathy-skills | 1.0.0 | 启用 | 1 个技能：karpathy-guidelines | [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) |
| code-simplifier | 1.0.0 | 启用 | 无技能；1 个 agent：code-simplifier | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) |
| claude-mem | 16.0.1 | **禁用** | 30 个技能、9 个 hook、自带 MCP 服务器 `mcp-search`；禁用后不加载 | [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) |

启用插件技能合计 101 个，agent 合计 31 个。

### 语言服务器插件（无技能，只提供 LSP）

jdtls-lsp（Java）、pyright-lsp（Python）、typescript-lsp（TypeScript/JavaScript）、clangd-lsp（C/C++），版本均为 1.0.0，来源 [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official)。

## MCP 服务器

以下 3 个为自建 stdio 服务器，配置位于 `~/.claude.json` 的 `mcpServers`。

| 名称 | 版本 | 安装方式 | 来源 | 说明 |
|---|---|---|---|---|
| github | 2.0.3 | 二进制 `~/.local/bin/github-mcp-server` | [github/github-mcp-server](https://github.com/github/github-mcp-server) | 通过 `github-mcp-server-launcher.sh` 启动，token 由 `gh auth token` 运行时注入，不落盘 |
| codebase-memory-mcp | 0.12.1 | 二进制 `~/.local/bin/codebase-memory-mcp` | [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | 代码图谱索引与查询，数据在 `~/.cache/codebase-memory-mcp/`；同时以 `hook-augment` 子命令挂到 PreToolUse/PostToolUse/SessionStart/SubagentStart |
| chrome-devtools | 1.12.0 | `npx -y chrome-devtools-mcp@latest` | [ChromeDevTools/chrome-devtools-mcp](https://github.com/ChromeDevTools/chrome-devtools-mcp) | 浏览器调试，启动参数 `--no-usage-statistics`；每次启动拉 `@latest`，实际版本随上游浮动 |

另有两个由插件自带的 MCP 服务器：context-mode 的 `context-mode`（启用），claude-mem 的 `mcp-search`（插件已禁用，不加载）。

## 本地技能、agents 与 hooks

本地技能位于 `~/.claude/skills/`，共 11 个，不经 marketplace 分发：

- 手写技能：`archify`、`blueprint-writer`、`prd-development`
- 其余 7 个：`brand`、`design`、`design-system`、`banner-design`、`slides`、`ui-styling`、`ui-ux-pro-max`
- `oil-ui` 是指向 `~/.agents/skills/oil-ui` 的软链接（该目录保存完整技能仓库副本）

`~/.claude/agents/` 有 3 个手写 agent：`codebase-memory-auditor`、`codebase-memory-scout`、`codebase-memory`。

`~/.claude/hooks/` 有 3 个脚本：`quality-gate.sh`（PostToolUse `Write|Edit --fast`、Stop `--full`）、`danger-guard.py`（PreToolUse Bash）、`notify-done.sh`（Stop 通知）。其余 hook 由插件提供。

## Marketplace

`claude plugin marketplace list` 共 11 个：

| 名称 | 来源 |
|---|---|
| anthropic-plugin-directory | 内置（Anthropic Directory） |
| claude-plugins-official | GitHub anthropics/claude-plugins-official |
| caveman | GitHub JuliusBrussee/caveman |
| karpathy-skills | GitHub multica-ai/andrej-karpathy-skills |
| slides-maker | GitHub addsumtech/slides_maker |
| trailofbits | GitHub trailofbits/skills |
| context-mode | GitHub mksglu/context-mode |
| thedotmack | GitHub thedotmack/claude-mem |
| dev-skills-local | 本地目录 `~/.claude/plugins/local/dev-skills-market` |
| anthropic-skills-local | 本地目录 `~/.claude/plugins/local/anthropic-skills-market` |
| cicd-skills-local | 本地目录 `~/.claude/plugins/local/cicd-skills-market` |

## 恢复要点

```bash
# 1. 添加 marketplace（GitHub 源）
claude plugin marketplace add anthropics/claude-plugins-official
claude plugin marketplace add JuliusBrussee/caveman
claude plugin marketplace add multica-ai/andrej-karpathy-skills
claude plugin marketplace add addsumtech/slides_maker
claude plugin marketplace add trailofbits/skills
claude plugin marketplace add mksglu/context-mode
claude plugin marketplace add thedotmack/claude-mem

# 2. 安装插件
claude plugin install superpowers@claude-plugins-official
claude plugin install caveman@caveman
# ……其余插件同理，格式为 <插件>@<marketplace>

# 3. MCP 依赖
npm i -g chrome-devtools-mcp

# 4. 二进制
# github-mcp-server、codebase-memory-mcp 放入 ~/.local/bin/
# github MCP 需要先 gh auth login
```

三个本地目录 marketplace（dev-skills、anthropic-skills、cicd-skills）没有上游仓库，无法用一条命令恢复，需要从原机器复制 `~/.claude/plugins/local/` 下的对应目录。本地技能（`~/.claude/skills/` 除 `oil-ui` 外的 10 个目录）同样不在本仓库，需单独备份。

## 未包含的内容

插件缓存（`~/.claude/plugins/cache`，约 900 MB）、marketplace 克隆（约 240 MB）、`~/.claude/settings.json`（含 API token、代理地址与模型 env）、`~/.cc-switch`（含 provider 密钥）、会话转录、hook 脚本正文和任何 token 都不在本仓库中。
