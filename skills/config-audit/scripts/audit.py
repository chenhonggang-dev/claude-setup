#!/usr/bin/env python3
"""config-audit: deterministic checks over Claude Code configuration layers.

Read-only. Emits JSON on stdout; the skill (the model) adds semantic findings
and renders the final report.

Usage:
  python3 -I audit.py [--home DIR] [--project DIR] [--json]
  python3 -I audit.py --selftest
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

SEV = {"P0": 0, "P1": 1, "P2": 2}

# id -> (severity, category, what it means)
RULES = {
    "agents-md-shadowed": ("P0", "silent-failure", "AGENTS.md 被 CLAUDE.md/CLAUDE.local.md 静默顶掉，团队规则整体不加载"),
    "secret-in-project-config": ("P0", "secret-exposure", "项目级可提交配置文件里有明文密钥"),
    "bypass-permissions": ("P0", "dangerous-permission", "项目级配置把权限默认模式设成 bypassPermissions"),
    "local-md-shadowed": ("P1", "silent-failure", "只有 CLAUDE.local.md 而没有 CLAUDE.md，共享说明可能被个人文件替代"),
    "mcp-duplicate-name": ("P1", "override-conflict", "同名 MCP 服务器在全局与项目级同时定义，项目级静默覆盖"),
    "mcp-missing-command": ("P1", "broken-reference", "MCP 服务器声明的命令在本机不存在，服务器会静默缺失"),
    "broad-allow-rule": ("P1", "dangerous-permission", "allow 规则过宽（如 Bash(*)），等于放开了权限边界"),
    "dangerous-hook-command": ("P1", "dangerous-permission", "hook 命令里含破坏性操作（rm -rf / git reset --hard / curl|sh）"),
    "skill-duplicate-across-layers": ("P1", "override-conflict", "同名技能同时存在于用户级与插件，内容可能不同，加载哪份不确定"),
    "plugin-version-drift": ("P1", "override-conflict", "插件缓存里同一插件有多个版本目录"),
    "empty-settings-file": ("P2", "redundant", "项目级 settings 文件是空对象，没有任何内容"),
    "plugin-skill-undeclared": ("P2", "inert-config", "技能在插件目录里但没写进插件清单，是否加载取决于版本"),
    "stale-project-entry": ("P2", "stale-reference", "~/.claude.json 里的项目条目指向已不存在的目录"),
    "settings-backup-pileup": ("P2", "redundant", "settings.json 的历史备份过多，是整文件覆盖式改动留下的"),
    "skill-dir-without-skill": ("P2", "broken-reference", "技能目录里没有 SKILL.md"),
    "plugin-skill-duplicate-copies": ("P2", "redundant", "同一插件技能在 marketplace 与 cache 中各有一份磁盘副本"),
}

SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_\-]{16,}|ghp_[A-Za-z0-9]{20,}|xox[bap]-[A-Za-z0-9\-]{10,})")
SECRET_KEYS = re.compile(r"(token|apikey|api_key|secret|password|authorization)", re.I)
DANGER_CMD = re.compile(
    r"(rm\s+-[a-z]*[rf][a-z]*\s|git\s+reset\s+--hard|curl[^|]*\|\s*(?:sh|bash)|wget[^|]*\|\s*(?:sh|bash)|>\s*/dev/|:\s*>\s*[^\s]+)")
BROAD_ALLOW = re.compile(r"^(Bash|Bash\(\*\)|Edit|Write|Read|WebFetch|.*\(\*\))$")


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


def add(findings, rid, path, evidence, fix, judged="script", **extra):
    sev, cat, _ = RULES[rid]
    item = {
        "id": rid,
        "severity": sev,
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
            add(findings, "skill-duplicate-across-layers",
                os.path.join(home, ".claude", "skills", name),
                "同名技能存在 %d 处：%s" % (len(places), ", ".join(layers)),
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
    snapshot["user_settings"] = {"path": path, "present": data is not None}
    if data is None:
        return
    snapshot["user_settings"]["keys"] = list(data.keys())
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
        if cmd and not shutil.which(cmd):
            add(findings, "mcp-missing-command", user_path,
                "MCP 服务器 %s 的命令 %s 不在 PATH 中" % (name, cmd),
                "安装该命令，或从配置里删掉这个服务器")
    for p, v in (data.get("projects") or {}).items():
        if not os.path.isdir(p):
            add(findings, "stale-project-entry", user_path,
                "项目条目指向不存在的目录：%s" % p,
                "从 ~/.claude.json 的 projects 里删掉这条（claude purge 也能清）",
                subject=os.path.basename(p))


def check_instruction_files(project, findings, snapshot):
    files = {n: os.path.join(project, n) for n in ("CLAUDE.md", "AGENTS.md", "CLAUDE.local.md")}
    present = {n: os.path.isfile(p) for n, p in files.items()}
    snapshot["instruction_files"] = {n: os.path.getsize(p) for n, p in files.items() if present[n]}
    if present["AGENTS.md"] and (present["CLAUDE.md"] or present["CLAUDE.local.md"]):
        which = "CLAUDE.md" if present["CLAUDE.md"] else "CLAUDE.local.md"
        add(findings, "agents-md-shadowed", files["AGENTS.md"],
            "项目同时有 AGENTS.md 和 %s；默认模式下 AGENTS.md 整体不加载" % which,
            "二选一：把 AGENTS.md 内容并入 CLAUDE.md 并删掉 AGENTS.md，或反过来")
    if present["CLAUDE.local.md"] and not present["CLAUDE.md"]:
        add(findings, "local-md-shadowed", files["CLAUDE.local.md"],
            "只有个人文件 CLAUDE.local.md 而没有 CLAUDE.md，AGENTS.md 已被顶掉",
            "补一个 CLAUDE.md（哪怕只是 @AGENTS.md），或删掉 CLAUDE.local.md")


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
    check_project_settings(project, findings, snapshot)
    check_hooks(home, project, findings)
    check_user_settings(home, findings, snapshot)
    check_mcp(home, project, findings, snapshot)
    check_skills(home, project, findings, snapshot)
    check_plugin_manifest(home, findings)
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
        result = run(home, project)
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
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest(here))
    result = run(os.path.abspath(args.home), os.path.abspath(args.project))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render(result))


if __name__ == "__main__":
    main()
