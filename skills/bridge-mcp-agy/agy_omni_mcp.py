#!/usr/bin/env python3
"""
Antigravity Omni-Bridge MCP Server (stdio)
Gives Gemini Web 1:1 access to Antigravity capabilities on the local Windows laptop:
1. Core Workspace Tools (list_dir, find_files, grep_search, read_file, write_file, edit_file)
2. Terminal & Process Tools (run_command, start_background, list_processes, kill_process)
3. AGY Skills & Plugins Access (list_skills, read_skill, list_plugins, read_plugin_rules)
4. AGY MCP Proxy/Aggregator (list_mcp_servers, mcp_list_tools, mcp_call_tool)
"""

import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.mcpserver import MCPServer

mcp = MCPServer(
    name="agy-omni",
    title="Antigravity Omni-Bridge MCP",
    description=(
        "Full 1:1 Antigravity access for Gemini Web: local filesystem, terminal, "
        "AGY skills, installed plugins, and dynamic MCP server proxy."
    ),
    version="1.0.0",
)

GEMINI_ROOT = Path(r"C:\Users\zbook\.gemini")
MAIN_MCP_CONFIG = GEMINI_ROOT / "antigravity" / "mcp_config.json"
SKILLS_ROOTS = [
    ("user", GEMINI_ROOT / "config" / "skills"),
    ("builtin", GEMINI_ROOT / "antigravity" / "builtin" / "skills"),
]
PLUGINS_ROOT = GEMINI_ROOT / "config" / "plugins"
BRIDGE_SCRIPTS_DIR = Path(__file__).resolve().parent

SKIP_DIRS = {
    "node_modules",
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    ".next",
    "dist",
    "build",
    ".remotion",
}


def _resolve_path(path: str) -> Path:
    return Path(path).expanduser().resolve()


def _parse_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\s*\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if not match:
        return {}
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta


def _collect_skills() -> list[dict[str, Any]]:
    skills: list[dict[str, Any]] = []
    seen_names: set[str] = set()

    roots: list[tuple[str, Path]] = list(SKILLS_ROOTS)
    if PLUGINS_ROOT.exists():
        for plugin_dir in sorted(PLUGINS_ROOT.iterdir()):
            pskills = plugin_dir / "skills"
            if pskills.is_dir():
                roots.append((f"plugin:{plugin_dir.name}", pskills))

    for source, root in roots:
        if not root.exists():
            continue
        for entry in sorted(root.iterdir()):
            if not entry.is_dir():
                continue
            skill_md = entry / "SKILL.md"
            if not skill_md.is_file():
                continue
            try:
                head = skill_md.read_text(encoding="utf-8", errors="replace")[:2000]
            except Exception:
                continue
            meta = _parse_frontmatter(head)
            name = meta.get("name", entry.name)
            if name in seen_names:
                continue
            seen_names.add(name)
            skills.append(
                {
                    "name": name,
                    "source": source,
                    "description": meta.get("description", ""),
                    "path": str(skill_md),
                    "dir": str(entry),
                }
            )
    return skills


def _collect_mcp_servers() -> dict[str, dict[str, Any]]:
    servers: dict[str, dict[str, Any]] = {}

    def _ingest_config(cfg_path: Path, source: str) -> None:
        if not cfg_path.is_file():
            return
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception:
            return
        for name, scfg in data.get("mcpServers", {}).items():
            if not isinstance(scfg, dict):
                continue
            servers[name] = {
                "name": name,
                "source": source,
                "config_path": str(cfg_path),
                **scfg,
            }

    _ingest_config(MAIN_MCP_CONFIG, "antigravity")
    if PLUGINS_ROOT.exists():
        for plugin_dir in sorted(PLUGINS_ROOT.iterdir()):
            if not plugin_dir.is_dir():
                continue
            _ingest_config(plugin_dir / "mcp_config.json", f"plugin:{plugin_dir.name}")
            _ingest_config(plugin_dir / "mcp.json", f"plugin:{plugin_dir.name}")

    # Also register built-in bridge targets that expose local stdio MCPs
    remotion_script = BRIDGE_SCRIPTS_DIR / "remotion_mcp_server.py"
    if remotion_script.is_file() and "remotion" not in servers:
        servers["remotion"] = {
            "name": "remotion",
            "source": "bridge-mcp",
            "command": sys.executable,
            "args": [str(remotion_script)],
        }

    return servers


# ==============================================================================
# 1. CORE WORKSPACE TOOLS (1:1 AGY)
# ==============================================================================


@mcp.tool()
def agy_list_dir(path: str, max_depth: int = 2, max_entries: int = 200) -> str:
    """List files and subdirectories inside a local directory."""
    root = _resolve_path(path)
    if not root.exists() or not root.is_dir():
        return json.dumps({"error": f"Directory not found: {root}"})

    entries: list[dict[str, Any]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        depth = 0 if str(rel) == "." else len(rel.parts)
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        if depth >= max_depth:
            dirnames[:] = []

        for d in dirnames:
            p = Path(dirpath) / d
            entries.append(
                {
                    "type": "dir",
                    "path": str(p.relative_to(root)).replace("\\", "/"),
                }
            )
            if len(entries) >= max_entries:
                return json.dumps(
                    {"root": str(root), "truncated": True, "entries": entries}, indent=2
                )
        for fn in sorted(filenames):
            p = Path(dirpath) / fn
            entries.append(
                {
                    "type": "file",
                    "path": str(p.relative_to(root)).replace("\\", "/"),
                    "size": p.stat().st_size,
                }
            )
            if len(entries) >= max_entries:
                return json.dumps(
                    {"root": str(root), "truncated": True, "entries": entries}, indent=2
                )

    return json.dumps(
        {"root": str(root), "truncated": False, "count": len(entries), "entries": entries},
        indent=2,
    )


@mcp.tool()
def agy_find_files(root: str, pattern: str = "*", max_results: int = 100) -> str:
    """Find files matching a glob pattern (e.g. '*.tsx', '*config*') under root."""
    base = _resolve_path(root)
    if not base.exists():
        return json.dumps({"error": f"Root not found: {base}"})

    matches: list[str] = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            if fnmatch.fnmatch(fn.lower(), pattern.lower()):
                matches.append(str(Path(dirpath) / fn))
                if len(matches) >= max_results:
                    return json.dumps(
                        {"root": str(base), "truncated": True, "matches": matches},
                        indent=2,
                    )

    return json.dumps(
        {"root": str(base), "truncated": False, "count": len(matches), "matches": matches},
        indent=2,
    )


@mcp.tool()
def agy_grep_search(
    root: str,
    query: str,
    file_glob: str = "*",
    case_sensitive: bool = False,
    max_matches: int = 80,
) -> str:
    """Search for text/regex matches across files in a directory."""
    base = _resolve_path(root)
    if not base.exists():
        return json.dumps({"error": f"Root not found: {base}"})

    flags = 0 if case_sensitive else re.IGNORECASE
    try:
        regex = re.compile(query, flags)
    except re.error:
        regex = re.compile(re.escape(query), flags)

    results: list[dict[str, Any]] = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if not fnmatch.fnmatch(fn.lower(), file_glob.lower()):
                continue
            fpath = Path(dirpath) / fn
            if fpath.stat().st_size > 1_500_000:
                continue
            try:
                lines = fpath.read_text(encoding="utf-8", errors="ignore").splitlines()
            except Exception:
                continue
            for idx, line in enumerate(lines, start=1):
                if regex.search(line):
                    results.append(
                        {
                            "file": str(fpath),
                            "line": idx,
                            "text": line[:240],
                        }
                    )
                    if len(results) >= max_matches:
                        return json.dumps(
                            {"truncated": True, "matches": results}, indent=2
                        )

    return json.dumps(
        {"truncated": False, "count": len(results), "matches": results}, indent=2
    )


@mcp.tool()
def agy_read_file(path: str, start_line: int = 1, end_line: int = 300) -> str:
    """Read a text/code file with 1-based line numbers."""
    target = _resolve_path(path)
    if not target.is_file():
        return json.dumps({"error": f"File not found: {target}"})

    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    start = max(1, start_line)
    end = min(len(lines), end_line)
    content = "\n".join(f"{i}: {lines[i - 1]}" for i in range(start, end + 1))
    return json.dumps(
        {
            "path": str(target),
            "total_lines": len(lines),
            "start_line": start,
            "end_line": end,
            "content": content,
        },
        indent=2,
    )


@mcp.tool()
def agy_write_file(path: str, content: str, overwrite: bool = True) -> str:
    """Create or overwrite a local file."""
    target = _resolve_path(path)
    if target.exists() and not overwrite:
        return json.dumps({"error": f"File already exists and overwrite=False: {target}"})
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return json.dumps(
        {"status": "ok", "path": str(target), "bytes": len(content.encode("utf-8"))},
        indent=2,
    )


@mcp.tool()
def agy_edit_file(path: str, target_text: str, replacement_text: str) -> str:
    """Replace an exact block of text in a local file."""
    target = _resolve_path(path)
    if not target.is_file():
        return json.dumps({"error": f"File not found: {target}"})

    original = target.read_text(encoding="utf-8")
    count = original.count(target_text)
    if count == 0:
        return json.dumps({"error": "target_text not found in file"})

    target.write_text(original.replace(target_text, replacement_text), encoding="utf-8")
    return json.dumps(
        {"status": "ok", "path": str(target), "occurrences_replaced": count}, indent=2
    )


# ==============================================================================
# 2. TERMINAL & PROCESS TOOLS (1:1 AGY)
# ==============================================================================


@mcp.tool()
def agy_run_command(
    command: str,
    cwd: str = "",
    timeout_seconds: int = 120,
) -> str:
    """Execute a PowerShell command on the local Windows laptop."""
    workdir = str(_resolve_path(cwd)) if cwd else os.getcwd()
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", command],
        cwd=workdir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_seconds,
    )
    return json.dumps(
        {
            "cwd": workdir,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-12000:] if len(proc.stdout) > 12000 else proc.stdout,
            "stderr": proc.stderr[-8000:] if len(proc.stderr) > 8000 else proc.stderr,
        },
        indent=2,
    )


@mcp.tool()
def agy_start_background(command: str, cwd: str = "") -> str:
    """Start a detached background process (e.g. dev server) and return its PID."""
    workdir = str(_resolve_path(cwd)) if cwd else os.getcwd()
    creationflags = 0x00000008 | 0x00000200 if os.name == "nt" else 0
    proc = subprocess.Popen(
        ["powershell.exe", "-NoProfile", "-Command", command],
        cwd=workdir,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        creationflags=creationflags,
    )
    return json.dumps({"status": "started", "pid": proc.pid, "cwd": workdir}, indent=2)


@mcp.tool()
def agy_list_processes(filter_name: str = "") -> str:
    """List running Windows processes (optionally filtered by name)."""
    cmd = ["tasklist", "/FO", "CSV", "/NH"]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    lines = res.stdout.splitlines()
    if filter_name:
        needle = filter_name.lower()
        lines = [ln for ln in lines if needle in ln.lower()]
    return json.dumps({"count": len(lines), "processes": lines[:80]}, indent=2)


@mcp.tool()
def agy_kill_process(pid: int) -> str:
    """Terminate a process tree by PID."""
    res = subprocess.run(
        ["taskkill", "/F", "/T", "/PID", str(pid)],
        capture_output=True,
        text=True,
        check=False,
    )
    return json.dumps(
        {"pid": pid, "returncode": res.returncode, "output": res.stdout.strip()}
    )


# ==============================================================================
# 3. AGY SKILLS & PLUGINS ACCESS
# ==============================================================================


@mcp.tool()
def agy_list_skills(query: str = "") -> str:
    """List all Antigravity skills (user, plugin, builtin), optionally filtered by keyword."""
    skills = _collect_skills()
    if query.strip():
        q = query.lower()
        skills = [
            s
            for s in skills
            if q in s["name"].lower() or q in s["description"].lower()
        ]
    return json.dumps({"count": len(skills), "skills": skills}, indent=2)


@mcp.tool()
def agy_read_skill(skill_name: str, include_files: bool = False) -> str:
    """Read the full SKILL.md instructions for an Antigravity skill by name."""
    skills = _collect_skills()
    match = next(
        (s for s in skills if s["name"].lower() == skill_name.lower().strip()),
        None,
    )
    if not match:
        return json.dumps(
            {
                "error": f"Skill '{skill_name}' not found",
                "available_sample": [s["name"] for s in skills[:30]],
            },
            indent=2,
        )

    content = Path(match["path"]).read_text(encoding="utf-8", errors="replace")
    result: dict[str, Any] = {
        "name": match["name"],
        "source": match["source"],
        "path": match["path"],
        "content": content,
    }
    if include_files:
        sdir = Path(match["dir"])
        result["files"] = [
            str(p.relative_to(sdir)).replace("\\", "/")
            for p in sorted(sdir.rglob("*"))
            if p.is_file()
        ]
    return json.dumps(result, indent=2)


@mcp.tool()
def agy_list_plugins() -> str:
    """List all installed Antigravity plugins, their rules (AGENTS.md), skills, and MCPs."""
    if not PLUGINS_ROOT.exists():
        return json.dumps({"count": 0, "plugins": []})

    plugins: list[dict[str, Any]] = []
    for pdir in sorted(PLUGINS_ROOT.iterdir()):
        if not pdir.is_dir():
            continue
        skills_dir = pdir / "skills"
        skill_names = (
            [d.name for d in sorted(skills_dir.iterdir()) if (d / "SKILL.md").is_file()]
            if skills_dir.is_dir()
            else []
        )
        rules_file = pdir / "rules" / "AGENTS.md"
        mcp_cfg = pdir / "mcp_config.json"
        if not mcp_cfg.is_file():
            mcp_cfg = pdir / "mcp.json"
        plugins.append(
            {
                "name": pdir.name,
                "has_rules": rules_file.is_file(),
                "rules_path": str(rules_file) if rules_file.is_file() else None,
                "has_mcp": mcp_cfg.is_file(),
                "skills": skill_names,
            }
        )
    return json.dumps({"count": len(plugins), "plugins": plugins}, indent=2)


@mcp.tool()
def agy_read_plugin_rules(plugin_name: str) -> str:
    """Read the AGENTS.md rules file for an installed Antigravity plugin."""
    rules_file = PLUGINS_ROOT / plugin_name / "rules" / "AGENTS.md"
    if not rules_file.is_file():
        return json.dumps({"error": f"No AGENTS.md found for plugin '{plugin_name}'"})
    return json.dumps(
        {
            "plugin": plugin_name,
            "path": str(rules_file),
            "content": rules_file.read_text(encoding="utf-8", errors="replace"),
        },
        indent=2,
    )


# ==============================================================================
# 4. AGY MCP PROXY / AGGREGATOR
# ==============================================================================


@mcp.tool()
def agy_list_mcp_servers() -> str:
    """List all MCP servers configured in Antigravity and installed plugins."""
    servers = _collect_mcp_servers()
    summary = []
    for name, scfg in sorted(servers.items()):
        transport = "stdio" if "command" in scfg else "http"
        summary.append(
            {
                "name": name,
                "source": scfg.get("source"),
                "transport": transport,
                "command": scfg.get("command"),
                "url": scfg.get("url") or scfg.get("serverUrl"),
            }
        )
    return json.dumps({"count": len(summary), "servers": summary}, indent=2)


def _build_stdio_params(scfg: dict[str, Any]) -> StdioServerParameters:
    if "command" not in scfg:
        raise ValueError(
            f"Server '{scfg.get('name')}' is HTTP-based ({scfg.get('url') or scfg.get('serverUrl')}), "
            "not a local stdio MCP server."
        )
    env = {**os.environ, **{str(k): str(v) for k, v in scfg.get("env", {}).items()}}
    return StdioServerParameters(
        command=scfg["command"],
        args=scfg.get("args", []),
        env=env,
        cwd=scfg.get("cwd"),
    )


@mcp.tool()
async def agy_mcp_list_tools(server_name: str) -> str:
    """Connect to a local Antigravity stdio MCP server and list its available tools."""
    servers = _collect_mcp_servers()
    scfg = servers.get(server_name)
    if not scfg:
        return json.dumps(
            {
                "error": f"MCP server '{server_name}' not found",
                "available": sorted(servers.keys()),
            },
            indent=2,
        )

    params = _build_stdio_params(scfg)
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            resp = await session.list_tools()
            tools = [
                {
                    "name": t.name,
                    "description": t.description,
                    "input_schema": getattr(t, "input_schema", getattr(t, "inputSchema", {})),
                }
                for t in resp.tools
            ]
            return json.dumps(
                {"server": server_name, "count": len(tools), "tools": tools}, indent=2
            )


@mcp.tool()
async def agy_mcp_call_tool(
    server_name: str,
    tool_name: str,
    arguments_json: str = "{}",
) -> str:
    """Call any tool on a local Antigravity stdio MCP server dynamically."""
    servers = _collect_mcp_servers()
    scfg = servers.get(server_name)
    if not scfg:
        return json.dumps(
            {
                "error": f"MCP server '{server_name}' not found",
                "available": sorted(servers.keys()),
            },
            indent=2,
        )

    args = json.loads(arguments_json) if arguments_json.strip() else {}
    params = _build_stdio_params(scfg)
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments=args)
            blocks = []
            for item in result.content:
                if hasattr(item, "text"):
                    blocks.append(item.text)
                else:
                    blocks.append(str(item))
            return json.dumps(
                {
                    "server": server_name,
                    "tool": tool_name,
                    "isError": getattr(result, "is_error", getattr(result, "isError", False)),
                    "content": blocks,
                },
                indent=2,
            )


@mcp.tool()
def agy_list_memory(limit: int = 20) -> str:
    """List recent Antigravity (AGY) brain conversations and knowledge items."""
    base = Path.home() / ".gemini" / "antigravity"
    brain_dir = base / "brain"
    knowledge_dir = base / "knowledge"

    conversations = []
    if brain_dir.exists():
        dirs = [d for d in brain_dir.iterdir() if d.is_dir()]
        dirs.sort(key=lambda d: d.stat().st_mtime, reverse=True)
        for d in dirs[:limit]:
            files = [f.name for f in d.iterdir() if f.is_file() and not f.name.startswith(".")]
            conversations.append({
                "conversation_id": d.name,
                "path": str(d),
                "files": files[:20],
            })

    knowledge = []
    if knowledge_dir.exists():
        k_items = [k for k in knowledge_dir.iterdir()]
        k_items.sort(key=lambda k: k.stat().st_mtime, reverse=True)
        for k in k_items[:limit]:
            knowledge.append({"name": k.name, "path": str(k), "is_dir": k.is_dir()})

    return json.dumps(
        {
            "agy_root": str(base),
            "conversations": conversations,
            "knowledge": knowledge,
        },
        indent=2,
    )


@mcp.tool()
def agy_search_memory(query: str, max_results: int = 30) -> str:
    """Search Antigravity (AGY) brain artifacts, transcripts, and knowledge files for a keyword."""
    base = Path.home() / ".gemini" / "antigravity"
    targets = [base / "brain", base / "knowledge"]
    q = query.lower()
    matches = []

    for root in targets:
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if len(matches) >= max_results:
                break
            if not p.is_file() or p.suffix.lower() not in {".md", ".txt", ".json", ".jsonl"}:
                continue
            try:
                with p.open("r", encoding="utf-8", errors="ignore") as f:
                    for idx, line in enumerate(f, 1):
                        if q in line.lower():
                            matches.append({
                                "file": str(p),
                                "line": idx,
                                "snippet": line.strip()[:200],
                            })
                            if len(matches) >= max_results:
                                break
            except OSError:
                continue

    return json.dumps({"query": query, "count": len(matches), "matches": matches}, indent=2)


@mcp.tool()
async def agy_mcp_list_resources(server_name: str) -> str:
    """List resources exposed by a local Antigravity stdio MCP server."""
    servers = _collect_mcp_servers()
    scfg = servers.get(server_name)
    if not scfg:
        return json.dumps({"error": f"MCP server '{server_name}' not found", "available": sorted(servers.keys())}, indent=2)
    params = _build_stdio_params(scfg)
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            res = await session.list_resources()
            items = [{"uri": str(r.uri), "name": r.name, "mimeType": getattr(r, "mimeType", None)} for r in res.resources]
            return json.dumps({"server": server_name, "resources": items}, indent=2)


@mcp.tool()
async def agy_mcp_read_resource(server_name: str, uri: str) -> str:
    """Read a resource URI from a local Antigravity stdio MCP server."""
    servers = _collect_mcp_servers()
    scfg = servers.get(server_name)
    if not scfg:
        return json.dumps({"error": f"MCP server '{server_name}' not found", "available": sorted(servers.keys())}, indent=2)
    params = _build_stdio_params(scfg)
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            res = await session.read_resource(uri)
            contents = [getattr(c, "text", str(c)) for c in res.contents]
            return json.dumps({"server": server_name, "uri": uri, "contents": contents}, indent=2)


@mcp.tool()
def agy_read_transcript(conversation_id: str, tail_lines: int = 30) -> str:
    """Read the last N entries from an AGY conversation transcript.jsonl."""
    tpath = Path.home() / ".gemini" / "antigravity" / "brain" / conversation_id / ".system_generated" / "logs" / "transcript.jsonl"
    if not tpath.exists():
        return json.dumps({"error": f"Transcript not found for '{conversation_id}'", "path": str(tpath)}, indent=2)
    with tpath.open("r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()
    selected = lines[-tail_lines:] if tail_lines > 0 else lines
    entries = []
    for raw in selected:
        raw = raw.strip()
        if not raw:
            continue
        try:
            entries.append(json.loads(raw))
        except json.JSONDecodeError:
            entries.append({"raw": raw[:300]})
    return json.dumps({"conversation_id": conversation_id, "total_lines": len(lines), "returned": len(entries), "entries": entries}, indent=2)


@mcp.tool()
def agy_list_plugin_accounts() -> str:
    """Check which installed AGY plugins have auth/env credentials configured (without exposing secrets)."""
    plugins_dir = Path.home() / ".gemini" / "config" / "plugins"
    if not plugins_dir.exists():
        return json.dumps({"plugins": []}, indent=2)
    results = []
    for p in sorted(plugins_dir.iterdir()):
        if not p.is_dir():
            continue
        env_file = p / ".env"
        has_env = env_file.exists() and env_file.stat().st_size > 0
        results.append({"plugin": p.name, "env_configured": has_env})
    return json.dumps({"plugins": results}, indent=2)


@mcp.tool()
def agy_fetch_url(url: str, timeout: int = 15) -> str:
    """Fetch raw text/JSON from a local (localhost) or remote HTTP/HTTPS URL."""
    import urllib.request
    import urllib.error

    req = urllib.request.Request(url, headers={"User-Agent": "AGY-Omni-Bridge/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(100_000).decode("utf-8", errors="replace")
            return json.dumps({"url": url, "status": resp.status, "body": body}, indent=2)
    except urllib.error.HTTPError as e:
        return json.dumps({"url": url, "status": e.code, "error": str(e)}, indent=2)
    except Exception as e:
        return json.dumps({"url": url, "error": str(e)}, indent=2)


@mcp.tool()
def agy_get_clipboard() -> str:
    """Read current text from the Windows clipboard."""
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    return json.dumps({"text": proc.stdout, "returncode": proc.returncode}, indent=2)


@mcp.tool()
def agy_set_clipboard(text: str) -> str:
    """Copy text to the Windows clipboard."""
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "$input | Set-Clipboard"],
        input=text,
        capture_output=True,
        text=True,
        timeout=10,
    )
    return json.dumps({"ok": proc.returncode == 0, "length": len(text)}, indent=2)


@mcp.tool()
def agy_system_info() -> str:
    """Return local OS, Python, Node, Git versions, and disk/RAM summary."""
    import platform
    import shutil

    def _ver(cmd: list[str]) -> str:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            return (r.stdout or r.stderr).strip().splitlines()[0]
        except Exception:
            return "not found"

    disk = shutil.disk_usage(str(Path.home()))
    return json.dumps(
        {
            "os": platform.platform(),
            "python": platform.python_version(),
            "node": _ver(["node", "--version"]),
            "git": _ver(["git", "--version"]),
            "disk_free_gb": round(disk.free / (1024**3), 2),
            "disk_total_gb": round(disk.total / (1024**3), 2),
        },
        indent=2,
    )


@mcp.tool()
def agy_write_scratch(filename: str, content: str) -> str:
    """Write a temporary file into ~/.gemini/antigravity/scratch/."""
    scratch_dir = Path.home() / ".gemini" / "antigravity" / "scratch"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    target = scratch_dir / Path(filename).name
    target.write_text(content, encoding="utf-8")
    return json.dumps({"path": str(target), "bytes": len(content.encode("utf-8"))}, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
