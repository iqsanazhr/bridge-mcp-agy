<div align="center">
  <img src="https://www.gstatic.com/images/branding/productlogos/gemini_2026/v1/web-96dp/logo_gemini_2026_color_2x_web_96dp.png" alt="Gemini Logo" width="110" />
  <h1>Bridge MCP AGY (<code>agy-omni</code>)</h1>
  <p>
    <strong>Plugin MCP resmi &amp; mandiri untuk menghubungkan Google Gemini Web secara 1:1 dengan AI Agent Google Antigravity (AGY) di laptop Windows lokal melalui satu endpoint <code>/mcp</code>.</strong>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?style=flat-square&logo=windows&logoColor=white" alt="Platform Windows 10/11" />
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/Protocol-MCP%20Server-10B981?style=flat-square" alt="Protocol MCP Server" />
    <img src="https://img.shields.io/badge/Target-Gemini%20Web-8E75B2?style=flat-square&logo=google-gemini&logoColor=white" alt="Target Gemini Web" />
  </p>
</div>

---

## ✨ Features

- **Workspace & File Access (1:1 AGY)**: `agy_list_dir`, `agy_find_files`, `agy_grep_search`, `agy_read_file`, `agy_write_file`, `agy_edit_file`
- **Terminal & Process Management**: `agy_run_command`, `agy_start_background`, `agy_list_processes`, `agy_kill_process`
- **AGY Skills & Plugins**: `agy_list_skills`, `agy_read_skill`, `agy_list_plugins`, `agy_read_plugin_rules`
- **Dynamic MCP Proxy**: `agy_list_mcp_servers`, `agy_mcp_list_tools`, `agy_mcp_call_tool` (access Remotion, Eldiru, ElevenLabs, Mendeley, CapCut, FilmCraft, Blender, QGIS, etc.)

---

## 📦 Installation (Antigravity Plugin)

1. Clone this repository into your Antigravity global plugins directory:
   ```powershell
   git clone https://github.com/iqsanazhr/bridge-mcp-agy.git "$env:USERPROFILE\.gemini\config\plugins\bridge-mcp-agy"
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
