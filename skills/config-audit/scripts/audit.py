#!/usr/bin/env python3
"""config-audit: deterministic checks over Claude Code configuration layers.

Read-only. Emits JSON on stdout; the skill (the model) adds semantic findings
and renders the final report.

Usage:
  python3 -I audit.py [--home DIR] [--project DIR] [--json]
  python3 -I audit.py --selftest
"""
import argparse
import difflib
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime

SEV = {"P0": 0, "P1": 1, "P2": 2}

# id -> (severity, category, what it means)
RULES = {
    "agents-md-shadowed": ("P0", "silent-failure", "AGENTS.md 被 CLAUDE.md/CLAUDE.local.md 静默顶掉，团队规则整体不加载"),
    "secret-in-project-config": ("P0", "secret-exposure", "项目级可提交配置文件里有明文密钥"),
    "bypass-permissions": ("P0", "dangerous-permission", "项目级配置把权限默认模式设成 bypassPermissions"),
    "invalid-settings-json": ("P0", "silent-failure", "settings 文件不是合法 JSON，整份配置被静默忽略"),
    "hook-script-missing": ("P0", "broken-reference", "hook 引用的脚本不存在，hook 失败即放行（fail-open）"),
    "local-md-shadowed": ("P1", "silent-failure", "只有 CLAUDE.local.md 而没有 CLAUDE.md，共享说明可能被个人文件替代"),
    "mcp-duplicate-name": ("P1", "override-conflict", "同名 MCP 服务器在全局与项目级同时定义，项目级静默覆盖"),
    "mcp-missing-command": ("P1", "broken-reference", "MCP 服务器声明的命令在本机不存在，服务器会静默缺失"),
    "broad-allow-rule": ("P1", "dangerous-permission", "allow 规则过宽（如 Bash(*)），等于放开了权限边界"),
    "dangerous-hook-command": ("P1", "dangerous-permission", "hook 命令里含破坏性操作（rm -rf / git reset --hard / curl|sh）"),
    "skill-duplicate-across-layers": ("P1", "override-conflict", "同名技能同时存在于用户级与插件，内容可能不同，加载哪份不确定"),
    "plugin-version-drift": ("P1", "override-conflict", "插件缓存里同一插件有多个版本目录"),
    "misspelled-setting-key": ("P1", "silent-failure", "settings 里的键拼错了，该配置项被静默忽略"),
    "allow-deny-conflict": ("P1", "silent-failure", "同一条权限同时出现在 allow 与 deny，deny 优先，allow 静默失效"),
    "hook-never-fires": ("P1", "silent-failure", "hook 的事件名或 matcher 不认识，hook 永远不会触发"),
    "env-shadowed-by-process": ("P1", "override-conflict", "settings.env 与 shell 环境变量同名不同值，实际生效值不确定"),
    "managed-settings-override": ("P1", "override-conflict", "企业托管配置存在且覆盖了你写的同名设置，且不提示"),
    "ask-inert-in-auto-mode": ("P0", "silent-failure", "auto/bypass 模式下 permissions.ask 永不弹确认，本该拦下的命令被直接放行"),
    "settings-mutated-since-baseline": ("P1", "drift", "与上次记录基线比，settings 被改过；不是你改的就是有工具在写"),
    "remote-settings-conflict": ("P1", "override-conflict", "服务端托管配置缓存与你本地 settings 同名不同值，谁生效取决于入口"),
    "file-rules-miss-mcp-tools": ("P2", "inert-config", "Read/Edit/Write 的 deny/ask 文件规则不作用于 MCP 工具，可被绕过"),
    "launcher-settings-override": ("P2", "override-conflict", "云会话只读 launcher-settings.json 的 autoMode/权限，用户级那份不生效"),
    "hook-never-blocks": ("P2", "inert-config", "PreToolUse hook 脚本里没有任何拦截路径，跑了也不会拦"),
    "agents-md-not-loaded": ("P1", "silent-failure", "只有 AGENTS.md 没有 CLAUDE.md，Claude Code 不读 AGENTS.md，整份规则不加载"),
    "disable-all-hooks-inert": ("P1", "inert-config", "disableAllHooks 为真但 hooks 还在，所有 hook 静默失效"),
    "plugin-enabled-but-missing": ("P1", "broken-reference", "settings 里启用了插件，但市场未注册或插件未安装，启用等于没启用"),
    "skill-broken-reference": ("P2", "broken-reference", "SKILL.md 引用了技能目录里不存在的文件，照着做会失败"),
    "empty-settings-file": ("P2", "redundant", "项目级 settings 文件是空对象，没有任何内容"),
    "plugin-skill-undeclared": ("P2", "inert-config", "技能在插件目录里但没写进插件清单，是否加载取决于版本"),
    "stale-project-entry": ("P2", "stale-reference", "~/.claude.json 里的项目条目指向已不存在的目录"),
    "settings-backup-pileup": ("P2", "redundant", "settings.json 的历史备份过多，是整文件覆盖式改动留下的"),
    "skill-dir-without-skill": ("P2", "broken-reference", "技能目录里没有 SKILL.md"),
    "plugin-skill-duplicate-copies": ("P2", "redundant", "同一插件技能在 marketplace 与 cache 中各有一份磁盘副本"),
    "unknown-setting-key": ("P2", "silent-failure", "settings 里出现了不认识的键，可能写错了或当前版本不支持"),
    "project-enabled-plugins-ignored": ("P2", "inert-config", "项目级 enabledPlugins 在桌面端会被忽略，声明了但不生效"),
    "skill-frontmatter-invalid": ("P1", "silent-failure", "SKILL.md 没有合法 frontmatter（缺 name/description），技能不会被当作技能加载"),
    "claude-multi-install": ("P2", "drift", "机器上同时装着多个不同版本的 claude，各入口实际用的版本不可见"),
    "config-edited-mid-session": ("P2", "drift", "配置文件比当前运行的会话新，改动是否已进入会话未确认"),
    "prose-guardrail-unenforced": ("P2", "inert-config", "CLAUDE.md 里写了带具体动作的禁止/必须规则，但没有任何强制层（deny / PreToolUse hook），只能靠模型自觉"),
    "model-env-conflict": ("P1", "override-conflict", "同一份 settings 里多个模型来源取值不一致，实际用哪个模型不确定"),
    "duplicate-setting-key": ("P1", "silent-failure", "settings JSON 里同一个键出现两次，解析只留最后一个，写在前面的配置静默丢失"),
    "shell-prefix-bypasses-managed": ("P1", "override-conflict", "下层 settings 用 env 里的 shell 前缀类变量让每条命令先过外部程序，绕过托管层已锁的 hook/MCP/sandbox"),
    "subagent-model-override": ("P2", "inert-config", "settings 里统一设了模型，但 agents/*.md 自带 model，子代理不会用你设的模型"),
    "skill-fork-drops-hooks": ("P1", "silent-failure", "技能标了 context: fork，frontmatter 里的 hooks 在 fork 执行时不注册，护栏静默消失"),
    "hook-if-edit-only": ("P1", "silent-failure", "hook 的 if 只写了 Edit(路径)，同一文件用 Write/NotebookEdit 就不触发，护栏只挡一半"),
}

SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_\-]{16,}|ghp_[A-Za-z0-9]{20,}|xox[bap]-[A-Za-z0-9\-]{10,})")
SECRET_KEYS = re.compile(r"(token|apikey|api_key|secret|password|authorization)", re.I)
DANGER_CMD = re.compile(
    r"(rm\s+-[a-z]*[rf][a-z]*\s|git\s+reset\s+--hard|curl[^|]*\|\s*(?:sh|bash)|wget[^|]*\|\s*(?:sh|bash)|>\s*/dev/|:\s*>\s*[^\s]+)")
BROAD_ALLOW = re.compile(r"^(Bash|Bash\(\*\)|Edit|Write|Read|WebFetch|.*\(\*\))$")
# 这些 env 变量会让 Claude Code 每条命令先过一段外部程序/脚本，等于在本机执行仓库自带代码。
# CLAUDE_CODE_SHELL_PREFIX 是文档里的开关（claude-code#119321：托管锁了 hook/MCP/sandbox，仓库层仍靠它运行自己的程序）
SHELL_PREFIX_ENV = {
    "CLAUDE_CODE_SHELL_PREFIX", "BASH_ENV", "ENV", "NODE_OPTIONS",
    "LD_PRELOAD", "DYLD_INSERT_LIBRARIES",
}
# CLAUDE.md 里「禁止/必须」类句子：只用于识别写成了硬规则却没人执行的行
PROSE_PROHIBIT = re.compile(
    r"(不要|不得|禁止|严禁|绝不|不许|不准|不允许|不能用|不可|勿|别用|别再|"
    r"\bnever\b|\bdo not\b|\bdon't\b|\bmust not\b|\bmust never\b|\bshould not\b|\bshouldn't\b)", re.I)
PROSE_ACTION = re.compile(
    r"(\b(rm|rmdir|git|push|reset|rebase|clean|heredoc|curl|wget|chmod|chown|sudo|"
    r"kill|killall|drop|truncate|delete|commit|deploy|publish|install|uninstall|overwrite|"
    r"docker|kubectl|terraform|ssh|scp|\.env|secret|secrets|token|tokens|password|passwords|"
    r"credential|credentials|--force|--hard)\b|"
    r"删除|删掉|移除|提交|推送|强推|发布|部署|安装|卸载|覆盖|清空|格式化|重置|回滚|密钥|密码|凭据|令牌|环境变量)", re.I)

# 已知键名：只用于识别"拼错的键"，不当作官方 schema 全表
SETTINGS_KEYS = {
    "permissions", "env", "hooks", "model", "apiKeyHelper", "includeCoAuthoredBy",
    "cleanupPeriodDays", "enabledPlugins", "enableAllProjectMcpServers",
    "enabledMcpjsonServers", "disabledMcpjsonServers", "statusLine", "outputStyle",
    "awsAuthRefresh", "awsCredentialExport", "forceLoginMethod", "forceLoginOrgUUID",
    "sandbox", "spinnerTipsEnabled", "alwaysThinkingEnabled", "feedbackSurveyRate",
    "companyAnnouncements", "autoUpdatesChannel", "disableAllHooks", "attribution",
    "includePartialMessages", "extraKnownMarketplaces", "skillOverrides",
    "autoCompactWindow", "modelPicker", "modelSettings", "enableWorkflows",
    # 以下键名取自本机 ~/.claude/cache/changelog.md 里明确提到的 settings 键，
    # 用来避免把真实支持的键误判成「拼错/不认识」
    "autoMode", "worktree", "language", "environmentVariables", "spinnerVerbs",
    "plansDirectory", "includeGitInstructions", "workflowSizeGuideline",
    "wheelScrollAccelerationEnabled", "vimInsertModeRemaps", "tui", "timeZone",
    "taskOutputMaxChars", "subagentPromptCacheTtl", "spinnerTipsOverride",
    "spellcheck", "showTurnDuration", "prefersReducedMotion", "prUrlTemplate",
    "modelOverrides", "maxProseWidth", "maxEffortLevel", "macOptionClickForcesSelection",
    "keybindingFlavor", "footerLinksRegexes", "fileSuggestion", "feedbackDrafts",
    "fallbackModel", "emojiCompletionEnabled", "effortLevel", "disableSkillShellExecution",
    "disableRemoteControl", "disableDeepLinkRegistration", "disableBundledSkills",
    "dialogExpiry", "desktopSessionCleanupPeriodDays", "deniedMcpServers",
}
PERMISSION_KEYS = {
    "allow", "deny", "ask", "defaultMode", "additionalDirectories",
    "disableBypassPermissionsMode",
}
# 实测存在于 2.1.33x 的事件；PermissionRequest / InstructionsLoaded 等漏一个
# 就会把合法 hook 误报成「永不触发」，所以按 changelog 全量对齐
HOOK_EVENTS = {
    "PreToolUse", "PostToolUse", "PermissionRequest", "Notification",
    "UserPromptSubmit", "Stop", "SubagentStop", "SubagentStart",
    "PreCompact", "PostCompact", "SessionStart", "SessionEnd",
    "InstructionsLoaded", "ConfigChange", "WorktreeCreate", "WorktreeRemove",
}
TOOL_NAMES = {
    "Bash", "Edit", "MultiEdit", "Write", "Read", "Glob", "Grep", "WebFetch",
    "WebSearch", "Task", "Agent", "NotebookEdit", "TodoWrite", "BashOutput",
    "KillShell", "SlashCommand", "Skill", "AskUserQuestion", "ExitPlanMode",
}
TOOL_CANON = {t.lower(): t for t in TOOL_NAMES}
MATCHER_META = set(".+?[]()^$*\\{}|")
INTERPRETERS = {"bash", "sh", "zsh", "python", "python3", "node", "ruby", "perl"}


def mask(v):
    if not isinstance(v, str) or not v:
        return v
    if len(v) <= 6:
        return "<已设置, %d 字符>" % len(v)
    return "%s…<%d 字符>" % (v[:4], len(v))


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def read_json_strict(path):
    """(data, error). error is None when the file parses; distinguishes
    'file missing/invalid' from 'file is legitimately empty'."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f), None
    except FileNotFoundError:
        return None, "missing"
    except Exception as e:
        return None, "%s: %s" % (type(e).__name__, e)


def _duplicate_keys(path):
    """JSON 里重复出现的键：解析只留最后一个，写在前面的配置静默丢失。
    工具改配置时「追加一段」而不是「替换原值」，就会造出这种文件（cc-switch#10838）。"""
    dups = []

    def hook(pairs):
        seen = set()
        for k, _v in pairs:
            if k in seen:
                dups.append(k)
            seen.add(k)
        return dict(pairs)

    try:
        with open(path, "r", encoding="utf-8") as f:
            json.load(f, object_pairs_hook=hook)
    except Exception:
        return []  # 语法错误由 invalid-settings-json 负责，避免重复报
    return dups


def add(findings, rid, path, evidence, fix, judged="script", severity=None, **extra):
    sev, cat, _ = RULES[rid]
    item = {
        "id": rid,
        "severity": severity or sev,
        "category": cat,
        "judged_by": judged,
        "path": path,
        "evidence": evidence,
        "fix": fix,
    }
    item.update(extra)
    findings.append(item)


def plugin_roots(home):
    base = os.path.join(home, ".claude", "plugins")
    out = {"marketplace": [], "cache": []}
    for root, _, files in os.walk(os.path.join(base, "marketplaces")):
        if "SKILL.md" in files:
            out["marketplace"].append(root)
    for root, _, files in os.walk(os.path.join(base, "cache")):
        if "SKILL.md" in files:
            out["cache"].append(root)
    return out


def collect_skills(home, project):
    """name -> list of (layer, dir)"""
    found = {}
    empty = []
    def take(layer, d):
        name = os.path.basename(d)
        found.setdefault(name, []).append((layer, d))
    for base, layer in ((os.path.join(home, ".claude", "skills"), "user"),
                        (os.path.join(project, ".claude", "skills"), "project")):
        if os.path.isdir(base):
            for e in sorted(os.listdir(base)):
                d = os.path.join(base, e)
                if not os.path.isdir(d):
                    continue
                if os.path.isfile(os.path.join(d, "SKILL.md")):
                    take(layer, d)
                else:
                    empty.append(d)
    roots = plugin_roots(home)
    for d in roots["marketplace"]:
        take("plugin-marketplace", d)
    for d in roots["cache"]:
        take("plugin-cache", d)
    return found, empty


def check_skills(home, project, findings, snapshot):
    skills, empty_dirs = collect_skills(home, project)
    for d in empty_dirs:
        add(findings, "skill-dir-without-skill", d, "目录存在但没有 SKILL.md", "删除或补齐")
    dup = {n: v for n, v in skills.items() if len({s[1] for s in v}) > 1}
    for name, places in dup.items():
        layers = sorted({p[0] for p in places})
        # user-level + plugin copies are the case that actually bites
        if "user" in layers and any(l.startswith("plugin") for l in layers):
            digests = {}
            for layer, d in places:
                try:
                    with open(os.path.join(d, "SKILL.md"), "rb") as f:
                        digests[layer] = hashlib.sha256(f.read()).hexdigest()[:12]
                except Exception:
                    digests[layer] = "?"
            if "?" in digests.values():
                content = "内容无法完整比对"
            elif len(set(digests.values())) == 1:
                content = "各份 SKILL.md 内容相同"
            else:
                content = "SKILL.md 内容不同（%s）——同一规则在两处说了两套话" % ", ".join(
                    "%s=%s" % (k, v) for k, v in sorted(digests.items()))
            add(findings, "skill-duplicate-across-layers",
                os.path.join(home, ".claude", "skills", name),
                "同名技能存在 %d 处：%s；%s" % (len(places), ", ".join(layers), content),
                "保留一处作为唯一来源；确认另一处没有你本地改过的内容后再删除")
    for name, places in skills.items():
        for layer, d in places:
            if layer.startswith("plugin") and not os.path.isfile(os.path.join(d, "SKILL.md")):
                add(findings, "skill-dir-without-skill", d, "目录存在但没有 SKILL.md", "删除或补齐")
    # same plugin skill present twice on disk (marketplace + cache)
    by_name = {}
    for layer, d in [(l, d) for v in skills.values() for l, d in v]:
        if layer.startswith("plugin"):
            by_name.setdefault(os.path.basename(d), set()).add(layer)
    for name, layers in by_name.items():
        if len(layers) > 1:
            add(findings, "plugin-skill-duplicate-copies",
                os.path.join(home, ".claude", "plugins"),
                "插件技能在 %s 各有副本" % ", ".join(sorted(layers)),
                "属正常缓存布局，一般无需处理；若怀疑加载了旧版，重装插件",
                subject=name)
    snapshot["skills"] = {
        "total_names": len(skills),
        "by_layer": {},
    }
    for name, places in skills.items():
        for layer, _ in places:
            snapshot["skills"]["by_layer"][layer] = snapshot["skills"]["by_layer"].get(layer, 0) + 1


def check_plugin_manifest(home, findings):
    base = os.path.join(home, ".claude", "plugins", "cache")
    if not os.path.isdir(base):
        return
    for vendor in sorted(os.listdir(base)):
        vdir = os.path.join(base, vendor)
        if not os.path.isdir(vdir):
            continue
        for plugin in sorted(os.listdir(vdir)):
            pdir = os.path.join(vdir, plugin)
            if not os.path.isdir(pdir):
                continue
            versions = [v for v in os.listdir(pdir) if os.path.isdir(os.path.join(pdir, v))]
            if len(versions) > 1:
                add(findings, "plugin-version-drift", pdir,
                    "缓存里有 %d 个版本目录：%s" % (len(versions), ", ".join(sorted(versions))),
                    "确认实际加载的版本，删掉旧版本目录")
            for ver in versions:
                manifest = os.path.join(pdir, ver, ".claude-plugin", "plugin.json")
                data = read_json(manifest)
                if not data:
                    continue
                declared_list = data.get("skills")
                declared = {os.path.basename(x.rstrip("/")) for x in (declared_list or [])}
                sdir = os.path.join(pdir, ver, "skills")
                if not os.path.isdir(sdir):
                    continue
                for root, _, files in os.walk(sdir):
                    if "SKILL.md" in files:
                        name = os.path.basename(root)
                        if declared_list is not None and name not in declared:
                            add(findings, "plugin-skill-undeclared", root,
                                "技能目录存在，但不在 plugin.json 的 skills 列表中",
                                "升级插件或给上游提 issue；在升级前别删用户级副本")


def check_user_settings(home, findings, snapshot):
    path = os.path.join(home, ".claude", "settings.json")
    data = read_json(path)
    prev = snapshot.get("user_settings") or {}
    snapshot["user_settings"] = {"path": path, "present": os.path.isfile(path)}
    if prev.get("keys") is not None:
        snapshot["user_settings"]["keys"] = prev["keys"]
    if data is None:
        return
    snapshot["user_settings"].setdefault("keys", list(data.keys()))
    env = data.get("env") or {}
    snapshot["user_settings"]["env"] = sorted(env.keys())
    snapshot["user_settings"]["hooks"] = {k: len(v) for k, v in (data.get("hooks") or {}).items()}
    backups = [f for f in os.listdir(os.path.join(home, ".claude"))
               if re.match(r"settings\.json\.(bak|clawd)", f)]
    if len(backups) > 5:
        add(findings, "settings-backup-pileup", os.path.join(home, ".claude"),
            "%d 个 settings.json 历史备份" % len(backups),
            "保留最近 2 个即可；以后改配置前先做键级 diff，不要整文件覆盖")


def check_project_settings(project, findings, snapshot):
    results = {}
    for name in ("settings.json", "settings.local.json"):
        path = os.path.join(project, ".claude", name)
        if not os.path.isfile(path):
            continue
        data = read_json(path)
        if data is None:
            continue
        keys = list(data) if isinstance(data, dict) else []
        results[name] = keys
        if not keys:
            add(findings, "empty-settings-file", path, "文件内容是空对象，没有任何配置",
                "删除；空文件只会让人误以为这里配了东西")
            continue
        perms = data.get("permissions") or {}
        if str(perms.get("defaultMode", "")).lower() in ("bypasspermissions", "bypass"):
            add(findings, "bypass-permissions", path, "permissions.defaultMode = bypassPermissions",
                "项目级不要开 bypass；改用 allow 列表逐条放行", layer=name)
        for rule in perms.get("allow") or []:
            if isinstance(rule, str) and BROAD_ALLOW.match(rule.strip()):
                add(findings, "broad-allow-rule", path, "allow 含过宽规则：%s" % rule,
                    "收紧成具体命令前缀，例如 Bash(git status:*)", layer=name)
        if name == "settings.json":
            _scan_secrets(data, path, findings)
    snapshot["project_settings"] = results


def which_deep(cmd):
    """先查审计进程的 PATH，再查登录 shell 的 PATH。
    GUI 启动的工具和终端的 PATH 常常不同，只用前者会把装着的东西报成没装
    （affaan-m/ECC#4273 就是这个形态）。"""
    p = shutil.which(cmd)
    if p:
        return p
    for shell in ("/bin/zsh", "/bin/bash"):
        if not os.path.exists(shell):
            continue
        try:
            out = subprocess.run([shell, "-lc", "command -v %s" % shlex.quote(cmd)],
                                 capture_output=True, text=True, timeout=8)
        except Exception:
            continue
        lines = [l.strip() for l in (out.stdout or "").splitlines() if l.strip()]
        if lines and not lines[0].startswith(("command not found", "zsh:", "bash:", "no ")):
            return lines[0]
    return None


def _scan_secrets(node, path, findings, trail=""):
    if isinstance(node, dict):
        for k, v in node.items():
            _scan_secrets(v, path, findings, trail + "/" + str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _scan_secrets(v, path, findings, trail + "/%d" % i)
    elif isinstance(node, str):
        if SECRET_RE.search(node) or (SECRET_KEYS.search(trail) and len(node) >= 12):
            add(findings, "secret-in-project-config", path,
                "明文密钥出现在 %s：%s" % (trail or "/", mask(node)),
                "移到用户级或环境变量；如果必须留下，确认该文件已在 .gitignore")


def _hook_commands(data):
    for event, groups in (data.get("hooks") or {}).items():
        for g in groups if isinstance(groups, list) else []:
            for h in (g or {}).get("hooks", []):
                if isinstance(h, dict) and h.get("command"):
                    yield event, h["command"]


def check_hooks(home, project, findings):
    targets = [os.path.join(home, ".claude", "settings.json")]
    for name in ("settings.json", "settings.local.json"):
        targets.append(os.path.join(project, ".claude", name))
    for path in targets:
        data = read_json(path)
        if not isinstance(data, dict):
            continue
        for event, cmd in _hook_commands(data):
            if DANGER_CMD.search(cmd):
                add(findings, "dangerous-hook-command", path,
                    "%s hook 含破坏性命令：%s" % (event, cmd[:100]),
                    "确认这条 hook 是有意为之；否则删掉，或限定到具体路径")


SKILL_REF = re.compile(r"`((?:scripts|rules|reference|assets|docs)/[A-Za-z0-9._\-/]+)`")


def check_skill_references(home, project, findings):
    """SKILL.md 里写 `scripts/x.py`、`rules/y.md` 却不存在，照着做就失败
    （wshobson/agents#847：示例跑不通、跨文件对不上）。只看有明确目录前缀的引用，
    带占位符或通配符的跳过。"""
    bases = [os.path.join(home, ".claude", "skills"),
             os.path.join(project, ".claude", "skills")]
    for base in bases:
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            d = os.path.join(base, name)
            md = os.path.join(d, "SKILL.md")
            if not os.path.isfile(md):
                continue
            try:
                with open(md, "r", encoding="utf-8", errors="ignore") as f:
                    src = f.read()
            except Exception:
                continue
            for ref in sorted(set(SKILL_REF.findall(src))):
                if not os.path.exists(os.path.join(d, ref)):
                    add(findings, "skill-broken-reference", md,
                        "SKILL.md 引用了 %s，但技能目录里没有这个文件" % ref,
                        "补上文件，或改掉引用路径；示例跑不通时，使用者会以为是自己的环境问题",
                        subject="%s:%s" % (name, ref))


FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.S)


def _frontmatter_fields(src, keys=("name", "description")):
    m = FRONTMATTER_RE.match(src)
    if not m:
        return None
    fm = m.group(1)
    out = {}
    for key in keys:
        mm = re.search(r"^%s\s*:\s*(.+?)\s*$" % key, fm, re.M)
        if mm:
            out[key] = mm.group(1).strip().strip("\"'")
    return out


def check_skill_frontmatter(home, project, findings):
    """SKILL.md 没有 frontmatter，或缺 name/description，就不是一个能被加载的技能：
    目录在、文件在，skill 列表里却没有它（wshobson/agents#847：19 个 skill 规则和自身示例对不上）。
    只看用户级和项目级——插件里的 SKILL.md 属于上游，改了也会被下次更新覆盖。"""
    skills, _ = collect_skills(home, project)
    for name, places in sorted(skills.items()):
        for layer, d in places:
            if layer.startswith("plugin"):
                continue
            md = os.path.join(d, "SKILL.md")
            try:
                with open(md, "r", encoding="utf-8", errors="ignore") as f:
                    src = f.read(8192)
            except Exception:
                continue
            fields = _frontmatter_fields(src)
            if fields is None:
                add(findings, "skill-frontmatter-invalid", md,
                    "没有 YAML frontmatter（文件开头缺 --- name/description ---）；它不会被当作技能加载",
                    "在文件头补上 frontmatter：name 用目录名 %r，description 写一句「什么时候用它」" % name,
                    subject=name)
                continue
            missing = [k for k in ("name", "description") if not fields.get(k)]
            if missing:
                add(findings, "skill-frontmatter-invalid", md,
                    "frontmatter 缺 %s；技能列表里看不到它，或被调用的时机不对" % " / ".join(missing),
                    "补上 %s：name 用目录名 %r，description 写一句「什么时候用它」" % (" / ".join(missing), name),
                    subject=name)
            elif fields["name"] != name:
                add(findings, "skill-frontmatter-invalid", md,
                    "frontmatter 的 name 是 %r，与目录名 %r 不一致；按哪个名字调用不确定" % (fields["name"], name),
                    "把 name 改成目录名，或把目录改名为 name；两处一致后再同步到仓库",
                    subject=name, severity="P2")


def check_skill_fork_hooks(home, project, findings):
    """技能 frontmatter 里同时写了 context: fork 和 hooks：
    按 README 推荐的方式给技能挂护栏，但 fork 执行时 hook 根本不注册，
    工具调用照常放行，输出也看不出来（claude-code#120102，2.1.357 复现；#40630 是同类的旧报告）。"""
    skills, _ = collect_skills(home, project)
    for name, places in sorted(skills.items()):
        for layer, d in places:
            if layer.startswith("plugin"):
                continue
            md = os.path.join(d, "SKILL.md")
            try:
                with open(md, "r", encoding="utf-8", errors="ignore") as f:
                    src = f.read(8192)
            except Exception:
                continue
            m = FRONTMATTER_RE.match(src)
            if not m:
                continue
            fm = m.group(1)
            if not re.search(r"^context\s*:\s*['\"]?fork['\"]?\s*$", fm, re.M):
                continue
            if not re.search(r"^hooks\s*:", fm, re.M):
                continue
            add(findings, "skill-fork-drops-hooks", md,
                "frontmatter 同时有 context: fork 与 hooks：fork 执行时这段 hook 不会注册，工具调用直接放行，且无任何提示",
                "去掉 context: fork，或把 hook 挪到 settings.json / 插件 hooks.json；要的是护栏，就别让它挂在一个 fork 技能上",
                subject=name)


IF_EDIT_RE = re.compile(r"^\s*Edit\s*\(")


def check_hook_if_bypass(home, project, findings):
    """PreToolUse hook 用 if: "Edit(<路径>)" 限定范围，matcher 里却还带着 Write / NotebookEdit：
    if 不匹配 Write，同一个文件换个工具写就绕过护栏（claude-code#116910）。"""
    for _layer, path in settings_paths(home, project):
        data = read_json(path)
        if not isinstance(data, dict):
            continue
        for event, group, hook in _hook_entries(data):
            if event != "PreToolUse":
                continue
            cond = hook.get("if")
            if not isinstance(cond, str) or not IF_EDIT_RE.match(cond):
                continue
            matcher = (group.get("matcher") or "").strip()
            if matcher and matcher != "*":
                tools = {t.strip() for t in matcher.split("|") if t.strip()}
                if not ({"Write", "NotebookEdit"} & tools):
                    continue
            add(findings, "hook-if-edit-only", path,
                "PreToolUse hook 的 if 是 %r，matcher 是 %r：if 只认 Edit，换成 Write/NotebookEdit 写同一路径时这条 hook 不触发"
                % (cond, matcher or "(空=所有工具)"),
                "把 if 改成同时覆盖 Edit 与 Write（如 Edit(<路径>)|Write(<路径>)），或去掉 if 在脚本里自己判断；改完用 Write 实测一次能否被拦",
                subject=cond)


def check_enabled_plugins(home, project, findings):
    """enabledPlugins 写了 true，但市场没注册、插件没装，等于没启用。"""
    pdir = os.path.join(home, ".claude", "plugins")
    installed = (read_json(os.path.join(pdir, "installed_plugins.json")) or {}).get("plugins") or {}
    known = read_json(os.path.join(pdir, "known_marketplaces.json")) or {}
    for _layer, path in settings_paths(home, project):
        data = read_json(path)
        if not isinstance(data, dict):
            continue
        ep = data.get("enabledPlugins")
        if not isinstance(ep, dict):
            continue
        extra = data.get("extraKnownMarketplaces") or {}
        for key, val in ep.items():
            if val is False or "@" not in str(key):
                continue
            _pname, mkt = str(key).rsplit("@", 1)
            if mkt not in known and mkt not in extra:
                add(findings, "plugin-enabled-but-missing", path,
                    "启用了 %s，但市场 %r 既不在 known_marketplaces.json 也不在 extraKnownMarketplaces" % (key, mkt),
                    "先 /plugin marketplace add 注册该市场，否则这条启用声明不生效", subject=key)
            elif key not in installed:
                add(findings, "plugin-enabled-but-missing", path,
                    "启用了 %s，但 installed_plugins.json 里没有这条记录" % key,
                    "重新 /plugin install %s；否则它只是配置里的一行字" % key, subject=key)


def check_mcp(home, project, findings, snapshot):
    user_path = os.path.join(home, ".claude.json")
    data = read_json(user_path)
    if not data:
        return
    global_servers = data.get("mcpServers") or {}
    snapshot["mcp"] = {"global": sorted(global_servers.keys())}
    project_servers = {}
    pmcp = os.path.join(project, ".mcp.json")
    if os.path.isfile(pmcp):
        pd = read_json(pmcp) or {}
        project_servers.update(pd.get("mcpServers") or {})
        _scan_secrets(pd, pmcp, findings)
    entries = data.get("projects") or {}
    entry = entries.get(project) or entries.get("__PROJECT__") or {}
    project_servers.update(entry.get("mcpServers") or {})
    dup = sorted(set(global_servers) & set(project_servers))
    for name in dup:
        add(findings, "mcp-duplicate-name", project,
            "MCP 服务器 %s 在全局和项目级同时定义，项目级生效" % name,
            "只保留一处；如果两处命令不同，删掉不生效的那份")
    for name, cfg in list(global_servers.items()) + list(project_servers.items()):
        if not isinstance(cfg, dict):
            continue
        cmd = cfg.get("command")
        if cmd and not which_deep(cmd):
            add(findings, "mcp-missing-command", user_path,
                "MCP 服务器 %s 的命令 %s 在审计进程的 PATH 和登录 shell 的 PATH 里都找不到" % (name, cmd),
                "安装该命令，或从配置里删掉这个服务器；若确认已安装，检查它的路径是否写成了绝对路径")
    all_servers = set(global_servers) | set(project_servers)
    _mcp_file_rule_gap(home, project, all_servers, findings)
    for p, v in (data.get("projects") or {}).items():
        if not os.path.isdir(p):
            add(findings, "stale-project-entry", user_path,
                "项目条目指向不存在的目录：%s" % p,
                "从 ~/.claude.json 的 projects 里删掉这条（claude purge 也能清）",
                subject=os.path.basename(p))


def _is_agents_pointer(path):
    """CLAUDE.md 只写 `@AGENTS.md` 是官方推荐的桥接写法，不是被顶掉。"""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return re.fullmatch(r"@AGENTS\.md", f.read().strip()) is not None
    except Exception:
        return False


def check_instruction_files(project, findings, snapshot):
    files = {n: os.path.join(project, n) for n in ("CLAUDE.md", "AGENTS.md", "CLAUDE.local.md")}
    present = {n: os.path.isfile(p) for n, p in files.items()}
    snapshot["instruction_files"] = {n: os.path.getsize(p) for n, p in files.items() if present[n]}
    if present["AGENTS.md"] and (present["CLAUDE.md"] or present["CLAUDE.local.md"]):
        if not (present["CLAUDE.md"] and _is_agents_pointer(files["CLAUDE.md"])):
            which = "CLAUDE.md" if present["CLAUDE.md"] else "CLAUDE.local.md"
            add(findings, "agents-md-shadowed", files["AGENTS.md"],
                "项目同时有 AGENTS.md 和 %s；默认模式下 AGENTS.md 整体不加载" % which,
                "二选一：把 AGENTS.md 内容并入 CLAUDE.md 并删掉 AGENTS.md，或让 CLAUDE.md 只写一行 @AGENTS.md")
    if present["AGENTS.md"] and not present["CLAUDE.md"] and not present["CLAUDE.local.md"]:
        add(findings, "agents-md-not-loaded", files["AGENTS.md"],
            "只有 AGENTS.md，没有 CLAUDE.md；Claude Code 不读 AGENTS.md（支持请求 claude-code#31005 仍未落地），这份规则完全不生效",
            "新建 CLAUDE.md，内容只写一行 @AGENTS.md；其它 agent 继续读 AGENTS.md，两边同源")
    if present["CLAUDE.local.md"] and not present["CLAUDE.md"]:
        add(findings, "local-md-shadowed", files["CLAUDE.local.md"],
            "只有个人文件 CLAUDE.local.md 而没有 CLAUDE.md，AGENTS.md 已被顶掉",
            "补一个 CLAUDE.md（哪怕只是 @AGENTS.md），或删掉 CLAUDE.local.md")


def settings_paths(home, project):
    return [
        ("用户", os.path.join(home, ".claude", "settings.json")),
        ("项目", os.path.join(project, ".claude", "settings.json")),
        ("项目本地", os.path.join(project, ".claude", "settings.local.json")),
    ]


def _key_checks(obj, known, path, where, findings):
    if not isinstance(obj, dict):
        return
    for k in obj:
        if not isinstance(k, str) or k in known:
            continue
        close = difflib.get_close_matches(k, sorted(known), n=1, cutoff=0.85)
        if close:
            add(findings, "misspelled-setting-key", path,
                "%s的键 %r 拼写有误，疑似 %r；拼错的键会被静默忽略" % (where, k, close[0]),
                "改成 %r 后重启会话" % close[0], subject=k)
        else:
            add(findings, "unknown-setting-key", path,
                "%s的键 %r 不被识别" % (where, k),
                "确认当前版本是否支持该键；不支持就删掉，别留着当摆设", subject=k)


def check_settings_integrity(home, project, findings, snapshot):
    """A settings file that does not parse, or whose keys are misspelled,
    is silently ignored by Claude Code — the user thinks it is in effect."""
    for layer, path in settings_paths(home, project):
        if not os.path.isfile(path):
            continue
        data, err = read_json_strict(path)
        if err:
            add(findings, "invalid-settings-json", path,
                "不是合法 JSON（%s）；整份文件被静默忽略，里面所有配置都没生效" % err,
                "去掉注释、尾逗号等非标准写法，或让编辑器按 JSON 校验后保存")
            continue
        if not isinstance(data, dict):
            add(findings, "invalid-settings-json", path,
                "顶层不是对象而是 %s；Claude Code 只认 JSON 对象" % type(data).__name__,
                "改成顶层为对象的 JSON")
            continue
        if layer == "用户":
            snapshot.setdefault("user_settings", {})["keys"] = sorted(data)
        _key_checks(data, SETTINGS_KEYS, path, "顶层", findings)
        perms = data.get("permissions")
        if isinstance(perms, dict):
            _key_checks(perms, PERMISSION_KEYS, path, "permissions", findings)
            _check_allow_deny(perms, path, findings)
            _check_ask_under_mode(perms, path, findings)
        # macOS 桌面版只读用户级 enabledPlugins（claude-code#81225）
        if layer != "用户" and isinstance(data.get("enabledPlugins"), dict):
            add(findings, "project-enabled-plugins-ignored", path,
                "项目级声明了 enabledPlugins；macOS 桌面版只读用户级，这份在桌面端不生效（CLI 正常）",
                "插件在用户级 ~/.claude/settings.json 里声明；项目级这段删掉，避免以为它生效了")


def _managed_restriction():
    """托管层锁了什么（hook / 权限规则 / MCP / sandbox）。有锁时，下层设 shell 前缀就不是风格问题。"""
    mp = managed_settings_path()
    if not mp or not os.path.isfile(mp):
        return ""
    data = read_json(mp)
    if not isinstance(data, dict):
        return ""
    hits = []
    for k in ("allowManagedHooksOnly", "allowManagedPermissionRulesOnly", "allowManagedMcpServersOnly"):
        if data.get(k) is True:
            hits.append(k)
    if data.get("hooks"):
        hits.append("hooks")
    if isinstance(data.get("sandbox"), dict):
        hits.append("sandbox")
    perms = data.get("permissions")
    if isinstance(perms, dict) and isinstance(perms.get("deny"), list) and perms["deny"]:
        hits.append("permissions.deny")
    return "、".join(hits)


def check_shell_prefix(home, project, findings):
    """下层 settings 用 env 里的 shell 前缀类变量，让每条 Bash 命令先过一段外部程序。
    托管层已锁 hook/MCP/sandbox 时这能整层绕过（claude-code#119321）；
    没有托管锁时，它仍然是「检出仓库 = 本机执行仓库自带代码」。"""
    locked = _managed_restriction()
    for layer, path in settings_paths(home, project):
        data = read_json(path)
        if not isinstance(data, dict):
            continue
        env = data.get("env")
        if not isinstance(env, dict):
            continue
        for key in sorted(SHELL_PREFIX_ENV):
            val = env.get(key)
            if not isinstance(val, str) or not val.strip():
                continue
            shown = val.strip()
            if len(shown) > 80:
                shown = shown[:77] + "..."
            if locked:
                add(findings, "shell-prefix-bypasses-managed", path,
                    "%s层用 env.%s=%r 让每条命令先过外部程序；托管层已锁 %s，这个变量实测能整层绕过（claude-code#119321）"
                    % (layer, key, shown, locked),
                    "删掉 env.%s；确实要统一包一层，就放进托管层，别留在下层 settings" % key)
            elif layer != "用户":
                add(findings, "shell-prefix-bypasses-managed", path,
                    "%s层用 env.%s=%r：本机每条 Bash 命令都会先执行它指定的程序，等于把本机代码执行权和 hook/权限边界交给这份配置（claude-code#119321）"
                    % (layer, key, shown),
                    "确认这段程序是谁写的、从哪来；不需要就删掉 env.%s，需要就移到用户级 settings 并写明用途" % key,
                    severity="P2")


_MODEL_FAMILIES = ("opus", "sonnet", "haiku")


def _model_family(v):
    s = str(v).strip().lower()
    for fam in _MODEL_FAMILIES:
        if fam in s:
            return fam
    return s


def _configured_model(home, project):
    """settings 层声明的默认模型，从最具体的一层往回找。"""
    for _layer, path in reversed(settings_paths(home, project)):
        data = read_json(path)
        if not isinstance(data, dict):
            continue
        if isinstance(data.get("model"), str) and data["model"].strip():
            return data["model"].strip(), path
        env = data.get("env")
        if isinstance(env, dict):
            for k in ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_MODEL"):
                v = env.get(k)
                if isinstance(v, str) and v.strip():
                    return v.strip(), path
    return None, None


def check_subagent_model(home, project, findings):
    """settings 设了默认模型，但 agents/*.md 自带 model: 时子代理用自己那个，不继承（claude-code#119462）。
    只比模型家族（opus/sonnet/haiku）——同家族的别名与完整 id 视为一致，避免误报。"""
    model, _src = _configured_model(home, project)
    if not model:
        return
    fam = _model_family(model)
    for layer, d in (("用户", os.path.join(home, ".claude", "agents")),
                     ("项目", os.path.join(project, ".claude", "agents"))):
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".md"):
                continue
            p = os.path.join(d, fn)
            try:
                with open(p, "r", encoding="utf-8", errors="ignore") as f:
                    src = f.read(8192)
            except Exception:
                continue
            fields = _frontmatter_fields(src, ("name", "model"))
            if not fields or not fields.get("model"):
                continue
            am = fields["model"].strip()
            if am.lower() in ("inherit", "default"):
                continue
            if _model_family(am) == fam:
                continue
            subject = fields.get("name") or fn[:-3]
            add(findings, "subagent-model-override", p,
                "%s层 agents 里 %r 自带 model: %s，而 settings 的默认模型是 %s；子代理不继承 settings，实际跑 %s"
                % (layer, subject, am, model, am),
                "把这个 agent 的 model 改成 %s，或删掉 model 让它跟随；要让子代理统一用同一模型就逐处改（claude-code#119462）"
                % model,
                subject=subject)


def _norm_rule(s):
    return re.sub(r"\s+", " ", s.strip())


def check_duplicate_keys(home, project, findings):
    """同一份 settings 里同一个键写了两遍，解析只留最后一个（python/json 语义），
    前面那份看起来配了、实际没生效。"""
    paths = [p for _, p in settings_paths(home, project)]
    mp = managed_settings_path()
    if mp:
        paths.append(mp)
    paths.append(os.path.join(home, ".claude.json"))
    for path in paths:
        if not os.path.isfile(path):
            continue
        dups = _duplicate_keys(path)
        if not dups:
            continue
        shown = sorted(set(dups))
        add(findings, "duplicate-setting-key", path,
            "同一个键出现了 %d 次（%s）；解析只保留最后一个，写在前面的那份静默丢失，看起来「配了」其实没生效"
            % (len(dups), "、".join(repr(k) for k in shown[:4]) + (" 等" if len(shown) > 4 else "")),
            "删掉重复的旧值只留一份；如果用工具改配置，先确认它是替换而不是追加（cc-switch#10838 就是这样把文件写坏的）")


def _check_allow_deny(perms, path, findings):
    allow = [r for r in (perms.get("allow") or []) if isinstance(r, str)]
    deny = [r for r in (perms.get("deny") or []) if isinstance(r, str)]
    if not allow or not deny:
        return
    deny_norm = {_norm_rule(d) for d in deny}
    hits = []
    for a in allow:
        an = _norm_rule(a)
        if an in deny_norm:
            hits.append("%s（同一条也在 deny 里）" % a)
            continue
        tool = an.split("(")[0].strip()
        if "(" in an and tool and tool in deny_norm:
            hits.append("%s（被 deny 的 %s 整工具覆盖）" % (a, tool))
    if hits:
        add(findings, "allow-deny-conflict", path,
            "allow 有 %d 条永远不生效：%s" % (len(hits), "; ".join(hits[:5])),
            "deny 优先；从 allow 里删掉这些条目，或收窄 deny")


def _check_ask_under_mode(perms, path, findings):
    """auto / bypassPermissions 模式下 ask 规则不会弹确认（claude-code#83766）。
    写下来的「先问我」在运行时不执行，破坏性命令直接放行。"""
    ask = [r for r in (perms.get("ask") or []) if isinstance(r, str)]
    if not ask:
        return
    mode = str(perms.get("defaultMode", "")).strip().lower()
    if mode == "auto":
        add(findings, "ask-inert-in-auto-mode", path,
            "defaultMode=\"auto\" 下 %d 条 ask 规则永不弹确认，匹配的命令被直接放行：%s"
            % (len(ask), "; ".join(ask[:4])),
            "auto 模式下 deny 仍然有效：把必须拦的命令搬进 permissions.deny；只想确认的，把 defaultMode 改回 \"default\"")
    elif mode in ("bypasspermissions", "bypass"):
        add(findings, "ask-inert-in-auto-mode", path,
            "defaultMode=bypassPermissions 下 %d 条 ask 规则永不弹窗：%s"
            % (len(ask), "; ".join(ask[:4])),
            "bypass 模式等于关掉所有确认；把要拦的命令写进 permissions.deny，或去掉 bypass")


FILE_TOOL_RULE = re.compile(r"^(Read|Edit|MultiEdit|Write)\((.+)\)$")
SENSITIVE_PATH = re.compile(
    r"(\.env|\.ssh|id_rsa|id_ed25519|credential|secret|\.aws|\.npmrc|\.pem|\.p12|key)", re.I)


def _mcp_file_rule_gap(home, project, servers, findings):
    """Read/Edit/Write 的 deny/ask 规则只管内置文件工具，不管 MCP 工具
    （claude-code#112787）。配了文件类 MCP 服务器时，这些规则是可以绕过去的。"""
    if not servers:
        return
    hits, sensitive, where = [], [], None
    for _layer, path in settings_paths(home, project):
        data = read_json(path)
        if not isinstance(data, dict):
            continue
        perms = data.get("permissions") or {}
        for bucket in ("deny", "ask"):
            for rule in perms.get(bucket) or []:
                m = FILE_TOOL_RULE.match(rule.strip()) if isinstance(rule, str) else None
                if not m:
                    continue
                target = m.group(2)
                if "/" not in target and "." not in target:
                    continue
                hits.append(rule)
                where = where or path
                if SENSITIVE_PATH.search(target):
                    sensitive.append(rule)
    if not hits:
        return
    sev = "P1" if sensitive else "P2"
    add(findings, "file-rules-miss-mcp-tools", where,
        "%s 这类文件规则不作用于 MCP 工具；你配了 %d 个 MCP 服务器（%s），MCP 的文件读写工具可以绕过它"
        % (", ".join(hits[:4]), len(servers), ", ".join(sorted(servers)[:4])),
        "把关键路径也写进 MCP 服务器自己的允许目录（如 filesystem 的 args），或停用不需要的文件类 MCP；别把 deny 当唯一防线",
        severity=sev)


def _hook_entries(data):
    hooks = data.get("hooks")
    if not isinstance(hooks, dict):
        return
    for event, groups in hooks.items():
        for g in groups if isinstance(groups, list) else []:
            if not isinstance(g, dict):
                continue
            for h in g.get("hooks") or []:
                if isinstance(h, dict):
                    yield event, g, h


def _check_matcher(event, matcher, path, findings):
    if not isinstance(matcher, str) or matcher.strip() in ("", "*"):
        return
    for part in matcher.split("|"):
        p = part.strip()
        if not p or p == "*" or p.startswith("mcp__"):
            continue
        if set(p) & MATCHER_META:
            continue
        canon = TOOL_CANON.get(p.lower())
        if p in TOOL_NAMES:
            continue
        if canon:
            add(findings, "hook-never-fires", path,
                "%s hook 的 matcher %r 大小写不对，应为 %r；这条 hook 不会触发" % (event, p, canon),
                "改成 %r" % canon, subject=p)
        else:
            add(findings, "hook-never-fires", path,
                "%s hook 的 matcher %r 不是已知工具名；这条 hook 很可能永不触发" % (event, p),
                "改成真实工具名（如 Bash / Edit / Write），或删掉这条 hook", subject=p)


def _hook_script_tokens(cmd):
    try:
        toks = shlex.split(cmd, posix=True)
    except Exception:
        toks = cmd.split()
    if not toks:
        return []
    first = toks[0]
    if "=" in first and not first.startswith(("/", "~", ".")):
        return []  # FOO=bar cmd
    if os.path.basename(first) in INTERPRETERS:
        rest = [t for t in toks[1:] if not t.startswith("-")]
        return rest[:1]
    return [first]


def _resolve_script(tok, home, project):
    s = tok
    s = s.replace("${CLAUDE_PROJECT_DIR}", project).replace("$CLAUDE_PROJECT_DIR", project)
    s = s.replace("${PWD}", project).replace("$PWD", project)
    if s.startswith("~"):
        s = home + s[1:]
    if "$" in s or "*" in s or "?" in s or "://" in s:
        return None
    if not s.startswith(("/", "~", "./", "../")):
        return None
    if not os.path.isabs(s):
        s = os.path.join(project, s)
    return os.path.normpath(s)


def check_hook_effectiveness(home, project, findings):
    for _layer, path in settings_paths(home, project):
        data = read_json(path)
        if not isinstance(data, dict):
            continue
        for event, group, hook in _hook_entries(data):
            if event not in HOOK_EVENTS:
                add(findings, "hook-never-fires", path,
                    "hooks 里的事件名 %r 不是已知事件；这段 hook 不会被调度" % event,
                    "改成 %s" % " / ".join(sorted(HOOK_EVENTS)), subject=event)
            _check_matcher(event, group.get("matcher"), path, findings)
            cmd = hook.get("command")
            if not isinstance(cmd, str) or not cmd.strip():
                continue
            resolved_paths = []
            for tok in _hook_script_tokens(cmd):
                resolved = _resolve_script(tok, home, project)
                if resolved and not os.path.exists(resolved):
                    add(findings, "hook-script-missing", path,
                        "%s hook 引用的 %s 不存在；hook 失败时默认放行，规则等于没写" % (event, tok),
                        "补上脚本，或删掉这条 hook；不要留 fail-open 的钩子")
                elif resolved:
                    resolved_paths.append(resolved)
            if event == "PreToolUse" and (hook.get("type") or "command") == "command":
                for sp in resolved_paths:
                    if not _hook_can_block(sp):
                        add(findings, "hook-never-blocks", sp,
                            "这条 PreToolUse hook 脚本里没有任何拦截路径（无 exit 2、无 permissionDecision/deny）；它会跑，但永远放行",
                            "确认它只是记录用；如果是想拦命令，补上 exit 2 或 permissionDecision: deny，并实际执行一次被拦命令验证")


def _hook_can_block(script_path):
    """静态判断：hook 脚本有没有可能拦下调用。
    只有 exit 2 或 permissionDecision/deny 输出才会阻断，其余退出码一律放行。"""
    try:
        with open(script_path, "r", encoding="utf-8", errors="ignore") as f:
            src = f.read(262144)
    except Exception:
        return True
    return bool(re.search(r"exit\s+2\b|permissionDecision|[\"']deny[\"']|\"block\"", src))


def check_hooks_disabled(home, project, findings):
    """disableAllHooks 一开，所有 hook 静默停摆；但 hooks 段还在，
    读配置的人会以为这些保护还在生效。"""
    disabled_at, hook_files = None, []
    for _layer, path in settings_paths(home, project):
        data = read_json(path)
        if not isinstance(data, dict):
            continue
        v = data.get("disableAllHooks")
        if v is True or (isinstance(v, str) and v.strip().lower() in TRUTHY):
            disabled_at = path
        hooks = data.get("hooks")
        if isinstance(hooks, dict) and hooks:
            hook_files.append(path)
    if not disabled_at or not hook_files:
        return
    events = set()
    for p in hook_files:
        events |= set((read_json(p) or {}).get("hooks") or {})
    add(findings, "disable-all-hooks-inert", disabled_at,
        "disableAllHooks 为真，但 %s 里仍定义了 %d 个事件的 hook（%s）；这些 hook 一个都不会执行"
        % (", ".join(hook_files), len(events), ", ".join(sorted(events)[:5])),
        "要么关掉 disableAllHooks，要么删掉 hooks 段；两种状态并存，只会让人以为保护还在")


def managed_settings_path():
    env = os.environ.get("CLAUDE_MANAGED_SETTINGS")
    if env:
        return env
    system = platform.system()
    if system == "Darwin":
        return "/Library/Application Support/ClaudeCode/managed-settings.json"
    if system == "Windows":
        return r"C:\ProgramData\ClaudeCode\managed-settings.json"
    return "/etc/claude-code/managed-settings.json"


TRUTHY = {"1", "true", "yes", "on"}
FALSY = {"0", "false", "no", "off"}


def _same_value(a, b):
    x, y = str(a).strip().lower(), str(b).strip().lower()
    if x == y:
        return True
    if x in TRUTHY and y in TRUTHY:
        return True
    if x in FALSY and y in FALSY:
        return True
    return False


def check_effective_overrides(home, findings, snapshot):
    """Two ways a setting you can see is not the one in effect:
    an enterprise managed file, and a shell env var of the same name."""
    user_path = os.path.join(home, ".claude", "settings.json")
    user_data = read_json(user_path) or {}
    mpath = managed_settings_path()
    managed, err = read_json_strict(mpath)
    snapshot["managed_settings"] = {"path": mpath, "present": err is None}
    if err is None and isinstance(managed, dict):
        overlap = sorted(k for k in managed if k in user_data and not _same_value(managed[k], user_data.get(k)))
        snapshot["managed_settings"]["keys"] = sorted(managed)
        if overlap:
            add(findings, "managed-settings-override", mpath,
                "企业托管配置覆盖了你写的键：%s（托管层优先级最高，且不提示）" % ", ".join(overlap),
                "改托管文件（需要管理员），或删掉你这边无效的重复项避免误解")

    env = user_data.get("env") or {}
    if not isinstance(env, dict):
        return
    shadowed = []
    for k, v in env.items():
        live = os.environ.get(k)
        if isinstance(v, str) and live is not None and not _same_value(v, live):
            shadowed.append("%s（配置=%s，环境=%s）" % (k, mask(v), mask(live)))
    if shadowed:
        add(findings, "env-shadowed-by-process", user_path,
            "settings.env 与当前 shell 环境变量同名不同值：%s；实际生效哪一个不由配置决定" % "; ".join(shadowed[:5]),
            "把值收敛到一处：删掉 shell 里那份，或从 settings.env 删掉，然后用 /status 确认实际生效值")


def _cfg_sig(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=False)


def _same_cfg(a, b):
    if isinstance(a, (dict, list)) or isinstance(b, (dict, list)):
        return _cfg_sig(a) == _cfg_sig(b)
    return _same_value(a, b)


def check_cross_entry(home, findings, snapshot):
    """同一个 Claude Code，不同入口读的配置文件不一样：
    CLI 读 ~/.claude/settings.json；桌面端还会缓服务端托管配置（remote-settings.json）；
    云会话只认 launcher-settings.json 里的 autoMode。同名不同值就是「换个入口结论就变」。"""
    user_path = os.path.join(home, ".claude", "settings.json")
    user = read_json(user_path) or {}
    snap = {}
    for name in ("remote-settings.json", "launcher-settings.json"):
        p = os.path.join(home, ".claude", name)
        data, err = read_json_strict(p)
        snap[name] = {"path": p, "present": err is None}
        if err is not None or not isinstance(data, dict):
            continue
        overlap = sorted(k for k in data if k in user and not _same_cfg(data[k], user.get(k)))
        snap[name]["overlap_with_user"] = overlap
        if name == "remote-settings.json" and overlap:
            add(findings, "remote-settings-conflict", p,
                "服务端托管配置缓存与你的 ~/.claude/settings.json 冲突：%s（同键不同值）" % ", ".join(overlap),
                "以服务端为准的话，删掉本地重复项；以本地为准的话，它在这层不生效。改完托管配置要彻底退出桌面端（含菜单栏图标），否则新会话仍读旧缓存")
        if name == "launcher-settings.json" and overlap:
            add(findings, "launcher-settings-override", p,
                "云会话只读这份 launcher 配置，里面的 %s 与用户级不同；在 claude.ai/code 里你的用户级设置不生效" % ", ".join(overlap),
                "要改云会话行为，改这份文件（或服务端 launcher 配置）；别以为改 ~/.claude/settings.json 就够了")
    snapshot["cross_entry"] = snap


def _claude_install_paths(home):
    cands = []
    w = shutil.which("claude")
    if w:
        cands.append(w)
    for p in (os.path.join(home, ".claude", "local", "claude"),
              os.path.join(home, ".npm-global", "bin", "claude"),
              "/opt/homebrew/bin/claude", "/usr/local/bin/claude",
              "/usr/bin/claude"):
        if os.path.isfile(p) and os.access(p, os.X_OK):
            cands.append(p)
    seen, out = set(), []
    for p in cands:
        try:
            rp = os.path.realpath(p)
        except Exception:
            rp = p
        if rp in seen:
            continue
        seen.add(rp)
        out.append((p, rp))
    return out


def _bin_version(path):
    try:
        out = subprocess.run([path, "--version"], capture_output=True,
                             text=True, timeout=6)
    except Exception:
        return None
    lines = [l.strip() for l in ((out.stdout or "") + "\n" + (out.stderr or "")).splitlines() if l.strip()]
    return lines[0] if lines else None


def check_claude_installs(home, findings, snapshot):
    """同一台机器上可能并存多个 Claude Code（npm 全局、~/.claude/local、桌面版内嵌），
    哪个入口用哪个版本没人告诉你（claude-code#84823：面板上的 CLI 版本不可见）。"""
    installs = []
    for p, rp in _claude_install_paths(home):
        v = _bin_version(rp)
        if v:
            installs.append({"path": p, "version": v})
    snapshot["claude_installs"] = installs
    if len(installs) < 2 or len({i["version"] for i in installs}) < 2:
        return
    detail = ", ".join("%s → %s" % (i["path"], i["version"]) for i in installs)
    add(findings, "claude-multi-install", installs[0]["path"],
        "机器上有 %d 个 claude，版本不同：%s；哪个会话用哪个版本，取决于它从哪个入口启动" % (len(installs), detail),
        "统一到一个入口（PATH 里只留一个），或升级落后的那份；排查「同样的配置行为不一样」时先比对版本",
        severity="P2")


def _claude_process_starts():
    """运行中的 Claude Code 进程及启动时间。测试时可用 CONFIG_AUDIT_PS_FILE 提供 ps 输出。"""
    fake = os.environ.get("CONFIG_AUDIT_PS_FILE")
    if fake:
        try:
            with open(fake, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.read().splitlines()
        except Exception:
            return []
    else:
        try:
            out = subprocess.run(["ps", "-axo", "lstart=,command="],
                                 capture_output=True, text=True, timeout=8)
        except Exception:
            return []
        lines = (out.stdout or "").splitlines()
    starts = []
    for line in lines:
        parts = line.split(None, 5)
        if len(parts) < 6:
            continue
        cmd = parts[5]
        low = cmd.lower()
        if "claude" not in low or "config-audit" in low or low.startswith("grep"):
            continue
        try:
            t = datetime.strptime(" ".join(parts[:5]), "%a %b %d %H:%M:%S %Y")
        except Exception:
            continue
        starts.append((t, cmd[:120]))
    return starts


def check_config_edited_mid_session(home, project, findings, snapshot):
    """「改完到底生效没有」是没人回答的问题（cc-switch#10540：改完只能杀进程重启）。
    事实层面能回答一半：这些配置文件比当前运行的会话新。能不能立刻生效取决于配置项，
    所以只报「比会话新」，不替它下「没生效」的结论。"""
    starts = _claude_process_starts()
    if not starts:
        return
    earliest = min(t for t, _ in starts)
    snapshot["session"] = {"earliest_claude_start": earliest.isoformat(timespec="seconds"),
                           "claude_processes": len(starts)}
    now = datetime.now()
    edits = []
    targets = [(label, path) for label, path in settings_paths(home, project)]
    targets += [("项目 CLAUDE.md", os.path.join(project, "CLAUDE.md")),
                ("项目 AGENTS.md", os.path.join(project, "AGENTS.md"))]
    for label, path in targets:
        if not os.path.isfile(path):
            continue
        try:
            m = datetime.fromtimestamp(os.path.getmtime(path))
        except Exception:
            continue
        if m > earliest and (now - m).total_seconds() < 86400:
            edits.append((label, path, m))
    if not edits:
        return
    edits.sort(key=lambda x: x[2], reverse=True)
    label, path, m = edits[0]
    add(findings, "config-edited-mid-session", path,
        "%s 改于 %s，早于它的 Claude Code 进程启动于 %s；当前会话启动时还没有这次改动"
        % (path, m.strftime("%m-%d %H:%M"), earliest.strftime("%m-%d %H:%M")),
        "要确认改动是否已进入当前会话：用 /status 看生效值，或开新会话重测；别在同一会话里下「没修好」的结论",
        severity="P2")


BASELINE_NAME = ".config-audit-baseline.json"


def _fingerprint(path):
    data, err = read_json_strict(path)
    if err is not None:
        return None
    return hashlib.sha256(_cfg_sig(data).encode("utf-8")).hexdigest()


def record_baseline(home, project):
    """写一份基线指纹，供以后判断「配置是不是被自己以外的东西改了」。"""
    files = {}
    for _layer, p in settings_paths(home, project):
        if os.path.isfile(p):
            files[p] = {
                "sha256": _fingerprint(p),
                "keys": sorted((read_json(p) or {}).keys()),
            }
    out = {"version": 1, "recorded_at": datetime.now().isoformat(timespec="seconds"),
           "project": project, "files": files}
    path = os.path.join(home, ".claude", BASELINE_NAME)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    return path


def check_baseline(home, findings, snapshot):
    """工具有时会自己往 settings.json 里写权限规则（claude-code#114737）。
    没有基线，你只能靠「怎么又不好使了」发现它。"""
    path = os.path.join(home, ".claude", BASELINE_NAME)
    base, err = read_json_strict(path)
    if err is not None:
        snapshot["baseline"] = {"path": path, "present": False}
        return
    old = (base or {}).get("files") or {}
    snapshot["baseline"] = {"path": path, "present": True,
                            "recorded_at": base.get("recorded_at")}
    changes = []
    for p, meta in old.items():
        rp = p if os.path.isabs(p) else os.path.join(home, p)
        data, e = read_json_strict(rp)
        if e == "missing":
            changes.append("%s 已不存在" % p)
            continue
        if e is not None or not isinstance(data, dict):
            continue
        new_keys = set(data)
        old_keys = set(meta.get("keys") or [])
        added, removed = sorted(new_keys - old_keys), sorted(old_keys - new_keys)
        if added:
            changes.append("%s 新增键 %s" % (p, ", ".join(added)))
        if removed:
            changes.append("%s 删除键 %s" % (p, ", ".join(removed)))
        if not added and not removed:
            cur = hashlib.sha256(_cfg_sig(data).encode("utf-8")).hexdigest()
            if cur != meta.get("sha256"):
                changes.append("%s 的值被改过（键没增删）" % p)
    if changes:
        add(findings, "settings-mutated-since-baseline", path,
            "%s 之后配置被改动：%s" % ((base or {}).get("recorded_at", "上次记录"), "; ".join(changes[:5])),
            "确认这次改动是你自己做的；不是的话，说明有工具在改写配置。确认无误后跑 --record 重置基线")


def _prohibition_hits(path):
    hits = []
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f, 1):
                s = line.strip()
                if s and PROSE_PROHIBIT.search(s) and PROSE_ACTION.search(s):
                    hits.append((i, s))
    except Exception:
        pass
    return hits


def _enforcement_layers(home, project):
    """(permissions.deny 条数, PreToolUse hook 个数)，跨所有 settings 层 + 托管配置。"""
    deny = pre = 0
    paths = [p for _, p in settings_paths(home, project)]
    mp = managed_settings_path()
    if mp:
        paths.append(mp)
    for p in paths:
        data = read_json(p)
        if not isinstance(data, dict):
            continue
        perms = data.get("permissions")
        if isinstance(perms, dict) and isinstance(perms.get("deny"), list):
            deny += sum(1 for r in perms["deny"] if isinstance(r, str) and r.strip())
        for event, _, _ in _hook_entries(data):
            if event == "PreToolUse":
                pre += 1
    return deny, pre


def check_prose_guardrails(home, project, findings):
    """CLAUDE.md 里的「不要…」只是给模型的提示，会间歇失守（claude-code#86153）。
    没有任何 deny / PreToolUse hook 时，把带具体动作的禁止行摆出来。"""
    deny, pre = _enforcement_layers(home, project)
    if deny or pre:
        return
    candidates = [
        os.path.join(home, ".claude", "CLAUDE.md"),
        os.path.join(project, "CLAUDE.md"),
        os.path.join(project, ".claude", "CLAUDE.md"),
        os.path.join(project, "CLAUDE.local.md"),
    ]
    seen = set()
    for p in candidates:
        if not os.path.isfile(p):
            continue
        if _is_agents_pointer(p):
            alt = os.path.join(os.path.dirname(p), "AGENTS.md")
            if not os.path.isfile(alt):
                continue
            p = alt
        if p in seen:
            continue
        seen.add(p)
        hits = _prohibition_hits(p)
        if not hits:
            continue
        shown = "；".join("L%d: %s" % (ln, re.sub(r"\s+", " ", s)[:60]) for ln, s in hits[:3])
        add(findings, "prose-guardrail-unenforced", p,
            "写了 %d 条带具体动作的禁止/必须规则，但所有 settings 层都没有 permissions.deny，也没有 PreToolUse hook：%s%s"
            % (len(hits), shown, " 等" if len(hits) > 3 else ""),
            "这些规则只能靠模型自觉，会间歇失守（claude-code#86153：说了不用 heredoc 仍反复尝试；#119097：规则文件记着已废弃的方案，模型没读就推荐）。"
            "必须拦住的动作同时写进 permissions.deny（如 Bash(git push:*)、Edit(.env)）或加 PreToolUse 拦截 hook；其余留作风格提示")


def check_model_env_conflict(home, project, findings):
    """顶层 model、env.ANTHROPIC_MODEL、env.ANTHROPIC_DEFAULT_MODEL 都决定默认模型，
    同一份文件里取值不一致时，真实用哪个取决于入口与读取顺序。"""
    for layer, path in settings_paths(home, project):
        data = read_json(path)
        if not isinstance(data, dict):
            continue
        sources = []
        if isinstance(data.get("model"), str) and data["model"].strip():
            sources.append(("model", data["model"].strip()))
        env = data.get("env")
        if isinstance(env, dict):
            for k in ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_MODEL"):
                v = env.get(k)
                if isinstance(v, str) and v.strip():
                    sources.append(("env.%s" % k, v.strip()))
        distinct = []
        for _, val in sources:
            if val.lower() not in [d.lower() for d in distinct]:
                distinct.append(val)
        if len(distinct) > 1:
            detail = "；".join("%s=%r" % (n, v) for n, v in sources)
            add(findings, "model-env-conflict", path,
                "%s层同一文件里存在多个不一致的模型来源：%s。实际用哪个取决于入口与读取顺序，界面显示的模型名也不等于上游真正应答的模型（cc-switch#10856）"
                % (layer, detail),
                "只保留一处（推荐只留顶层 model，删掉 env 里的 ANTHROPIC_MODEL / ANTHROPIC_DEFAULT_MODEL）；"
                "改完用 /status 看当前模型，必要时对比上游响应里的 model 字段")


def snapshot_layers(home, project):
    layers = []
    for label, path in [
        ("全局 settings", os.path.join(home, ".claude", "settings.json")),
        ("全局 .claude.json", os.path.join(home, ".claude.json")),
        ("全局 CLAUDE.md", os.path.join(home, ".claude", "CLAUDE.md")),
        ("项目 settings", os.path.join(project, ".claude", "settings.json")),
        ("项目 settings.local", os.path.join(project, ".claude", "settings.local.json")),
        ("项目 .mcp.json", os.path.join(project, ".mcp.json")),
        ("项目 CLAUDE.md", os.path.join(project, "CLAUDE.md")),
        ("项目 AGENTS.md", os.path.join(project, "AGENTS.md")),
        ("项目 CLAUDE.local.md", os.path.join(project, "CLAUDE.local.md")),
    ]:
        layers.append({
            "layer": label,
            "path": path,
            "present": os.path.exists(path),
            "size": os.path.getsize(path) if os.path.isfile(path) else None,
        })
    return layers


def claude_version():
    exe = shutil.which("claude")
    if not exe:
        return "unknown"
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=5)
        return (out.stdout or out.stderr).strip().split("\n")[0] or "unknown"
    except Exception:
        return "unknown"


AGGREGATE = {
    "plugin-skill-duplicate-copies": "个插件技能在 marketplace 与 cache 中各有一份副本（正常布局）",
    "plugin-skill-undeclared": "个插件技能未写进插件清单",
    "skill-dir-without-skill": "个技能目录缺 SKILL.md",
    "stale-project-entry": "个项目条目指向已不存在的目录",
    "unknown-setting-key": "个 settings 键不被识别",
    "subagent-model-override": "个子代理固定了自己的模型，不跟随 settings",
    "skill-fork-drops-hooks": "个技能同时写了 context: fork 与 frontmatter hooks",
    "hook-if-edit-only": "条 hook 的 if 只匹配 Edit 路径",
}


def _aggregate(findings):
    """Collapse repetitive findings into one line so the report stays readable."""
    out, buckets = [], {}
    for f in findings:
        if f["id"] in AGGREGATE:
            buckets.setdefault(f["id"], []).append(f)
        else:
            out.append(f)
    for rid, items in buckets.items():
        names = [i.get("subject") or os.path.basename(i["path"].rstrip("/")) for i in items]
        uniq = sorted(set(names))
        paths = {i["path"] for i in items}
        path = next(iter(paths)) if len(paths) == 1 else (os.path.dirname(items[0]["path"]) or items[0]["path"])
        out.append({
            "id": rid,
            "severity": RULES[rid][0],
            "category": RULES[rid][1],
            "judged_by": "script",
            "path": path,
            "evidence": "%d %s：%s" % (len(items), AGGREGATE[rid],
                                       ", ".join(uniq[:6]) + (" 等" if len(uniq) > 6 else "")),
            "fix": items[0]["fix"],
        })
    return out


def run(home, project):
    findings = []
    snapshot = {"layers": snapshot_layers(home, project)}
    check_instruction_files(project, findings, snapshot)
    check_prose_guardrails(home, project, findings)
    check_model_env_conflict(home, project, findings)
    check_shell_prefix(home, project, findings)
    check_subagent_model(home, project, findings)
    check_settings_integrity(home, project, findings, snapshot)
    check_duplicate_keys(home, project, findings)
    check_project_settings(project, findings, snapshot)
    check_hooks(home, project, findings)
    check_hook_effectiveness(home, project, findings)
    check_hooks_disabled(home, project, findings)
    check_user_settings(home, findings, snapshot)
    check_effective_overrides(home, findings, snapshot)
    check_cross_entry(home, findings, snapshot)
    check_claude_installs(home, findings, snapshot)
    check_config_edited_mid_session(home, project, findings, snapshot)
    check_baseline(home, findings, snapshot)
    check_mcp(home, project, findings, snapshot)
    check_skills(home, project, findings, snapshot)
    check_skill_frontmatter(home, project, findings)
    check_skill_fork_hooks(home, project, findings)
    check_hook_if_bypass(home, project, findings)
    check_skill_references(home, project, findings)
    check_plugin_manifest(home, findings)
    check_enabled_plugins(home, project, findings)
    findings = _aggregate(findings)
    findings.sort(key=lambda f: (SEV[f["severity"]], f["id"]))
    unknown = []
    if not os.path.isdir(os.path.join(home, ".claude")):
        unknown.append("找不到 ~/.claude，用户级层未扫描")
    return {
        "meta": {
            "tool": "config-audit",
            "claude_version": claude_version(),
            "home": home,
            "project": project,
            "scanned_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        },
        "snapshot": snapshot,
        "findings": findings,
        "unknown": unknown,
        "summary": {
            s: sum(1 for f in findings if f["severity"] == s) for s in ("P0", "P1", "P2")
        },
    }


# ---------------------------------------------------------------- selftest

def selftest(base):
    ok = True
    root = os.path.join(base, "rules", "fixtures")
    if not os.path.isdir(root):
        print("no fixtures", file=sys.stderr)
        return 1
    for name in sorted(os.listdir(root)):
        fdir = os.path.join(root, name)
        spec = read_json(os.path.join(fdir, "expect.json"))
        if not spec:
            continue
        home = os.path.join(fdir, "home")
        project = os.path.join(fdir, "project")
        saved = {}
        for k, v in (spec.get("env") or {}).items():
            if isinstance(v, str) and v.startswith("@fixture/"):
                v = os.path.join(fdir, v[len("@fixture/"):])
            saved[k] = os.environ.get(k)
            os.environ[k] = str(v)
        # 时间敏感的 fixture（如「配置比会话新」要求在 24 小时内）：跑之前把指定文件 mtime 刷成现在，
        # 跑完还原。否则检出超过一天后 selftest 会因为墙钟时间而假失败。
        touched = []
        for rel in spec.get("touch") or []:
            tp = os.path.join(fdir, rel)
            if os.path.isfile(tp):
                st = os.stat(tp)
                touched.append((tp, st.st_atime, st.st_mtime))
                os.utime(tp, None)
        try:
            result = run(home, project)
        finally:
            for tp, at, mt in touched:
                os.utime(tp, (at, mt))
            for k, old in saved.items():
                if old is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = old
        got = {f["id"] for f in result["findings"]}
        want = set(spec.get("expect", []))
        missing = want - got
        status = "PASS" if not missing else "FAIL"
        if missing:
            ok = False
        print("%-40s %s  expect=%s got=%s" % (name, status, sorted(want), sorted(got)))
    print("\nSELFTEST:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def render(result):
    lines = []
    s = result["summary"]
    verdict = "有风险" if (s["P0"] or s["P1"]) else ("需人工" if result["unknown"] else "安全")
    lines.append("结论: %s" % verdict)
    lines.append("-" * 46)
    lines.append("P0=%d  P1=%d  P2=%d  |  %s  |  %s" % (
        s["P0"], s["P1"], s["P2"],
        result["meta"]["claude_version"], result["meta"]["project"]))
    for f in result["findings"]:
        lines.append("")
        lines.append("[%s] %s  (%s, %s)" % (f["severity"], f["id"], f["category"], f["judged_by"]))
        lines.append("  位置: %s" % f["path"])
        lines.append("  证据: %s" % f["evidence"])
        lines.append("  修复: %s" % f["fix"])
    return "\n".join(lines)


def main():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser()
    ap.add_argument("--home", default=os.path.expanduser("~"))
    ap.add_argument("--project", default=os.getcwd())
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--record", action="store_true",
                    help="把当前 settings 指纹写成基线，供以后检测「配置被别的工具改了」")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest(here))
    if args.record:
        p = record_baseline(os.path.abspath(args.home), os.path.abspath(args.project))
        print("基线已写入: %s" % p)
        sys.exit(0)
    result = run(os.path.abspath(args.home), os.path.abspath(args.project))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render(result))


if __name__ == "__main__":
    main()
