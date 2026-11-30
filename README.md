# Bridge MCP AGY (`agy-omni`)

Full 1:1 **Antigravity (AGY) Omni-Bridge** plugin for **Google Gemini Web**.  
Gives Gemini Web complete access to local Windows files, PowerShell terminal, background processes, all AGY skills (`SKILL.md`), installed plugins (`AGENTS.md`), and dynamic MCP proxy calls via a single `/mcp` endpoint.

---

## ✨ Features

- **Workspace & File Access (1:1 AGY)**: `agy_list_dir`, `agy_find_files`, `agy_grep_search`, `agy_read_file`, `agy_write_file`, `agy_edit_file`
- **Terminal & Process Management**: `agy_run_command`, `agy_start_background`, `agy_list_processes`, `agy_kill_process`
- **AGY Skills & Plugins**: `agy_list_skills`, `agy_read_skill`, `agy_list_plugins`, `agy_read_plugin_rules`
- **Dynamic MCP Proxy**: `agy_list_mcp_servers`, `agy_mcp_list_tools`, `agy_mcp_call_tool` (access Remotion, Eldiru, ElevenLabs, Mendeley, CapCut, FilmCraft, Blender, QGIS, etc.)

---

## 📦 Installation (Antigravity Plugin)

1. Clone or copy this repository into your Antigravity global plugins directory:
   ```powershell
   git clone https://github.com/<your-username>/bridge-mcp-agy.git "$env:USERPROFILE\.gemini\config\plugins\bridge-mcp-agy"
   ```
2. Reload or open **Customizations > Plugins** in Antigravity.

---

## 🚀 Usage

1. Start the Omni-Bridge server:
   ```powershell
   python "$env:USERPROFILE\.gemini\config\plugins\bridge-mcp-agy\skills\bridge-mcp-agy\run_bridge.py"
   ```
   *(Optional Bearer token protection: `run_bridge.py --apiKey YOUR_SECRET_KEY`)*
2. Copy the **MCP Server URL** ending in `/mcp` (exposed via ngrok).
3. In **Google Gemini Web**, open **Settings > Connected Apps > Add a custom app** (or **Connect to an MCP server**), paste the URL, and click **Connect**.

---

## 📁 Structure

```text
bridge-mcp-agy/
├── plugin.json
├── README.md
└── skills/
    └── bridge-mcp-agy/
        ├── SKILL.md
        └── run_bridge.py
```
