---
name: bridge-mcp-agy
description: Full 1:1 Antigravity (AGY) Omni-Bridge for Google Gemini Web. Gives Gemini Web complete access to local Windows files, PowerShell terminal, background processes, all AGY skills (SKILL.md), installed plugins (AGENTS.md), and dynamic MCP proxy calls (Remotion, Eldiru, ElevenLabs, Mendeley, CapCut, FilmCraft, Blender, QGIS, etc.) via a single /mcp endpoint.
---

# Antigravity Omni-Bridge (1:1 AGY Access for Gemini Web)

Skill ini memandu **Google Gemini Web** untuk beroperasi **1:1 layaknya Antigravity (AGY)** di laptop Windows lokal melalui 1 server MCP induk (`agy-omni`).

---

## 🧭 Panduan Aktivasi Bridge (Di Laptop / Antigravity)

1. Jalankan salah satu perintah berikut di Antigravity atau PowerShell:
   ```powershell
   python "C:\Users\zbook\.gemini\config\plugins\bridge-mcp-agy\skills\bridge-mcp-agy\run_bridge.py"
   ```
   *(Atau dengan proteksi Bearer token: `run_bridge.py --apiKey RAHASIA_ANDA`)*
2. Salin **MCP Server URL** (berakhiran `/mcp`).
3. Di Gemini Web, buka **Settings > Connected Apps > Add a custom app** (atau modal **Connect to an MCP server**), tempelkan URL tersebut, dan klik **Connect**.

---

## 🛠️ Protokol Kerja 1:1 Ala Antigravity (Hard Rules)

Saat menerima tugas dari pengguna di Gemini Web, ikuti alur kerja baku Antigravity berikut:

1. **Cek Skill yang Relevan Dulu:**
   - Sebelum mengerjakan tugas khusus (misal Remotion, makalah FPIK, Eldiru, UI/UX, ElevenLabs, Mendeley, CapCut), panggil `agy_list_skills(query=...)` lalu `agy_read_skill(skill_name=...)` agar Anda mengikuti SOP, template, dan standar terbaru yang tersimpan di laptop.
   - Jika melibatkan plugin (seperti `eldiru`, `elevenlabs`, `mendeley`, `blender`, `qgis`), panggil `agy_read_plugin_rules(plugin_name=...)` untuk mematuhi aturan keamanannya (misal *Safety Guard* Eldiru).
2. **Locate Before Reading & Edit Presisi:**
   - Gunakan `agy_find_files` / `agy_grep_search` sebelum membaca file besar.
   - Baca rentang baris dengan `agy_read_file(path, start_line, end_line)`.
   - Gunakan `agy_edit_file` untuk perubahan terarah tanpa menimpa seluruh isi file.
3. **Akses Seluruh MCP Lokal via Proxy:**
   - Panggil `agy_list_mcp_servers()` untuk melihat semua MCP yang terpasang di Antigravity & plugin (termasuk `remotion`, `eldiru`, `elevenlabs`, `mendeley`, `capcut`, `filmcraft`, `blender`, `qgis`, dll.).
   - Panggil `agy_mcp_list_tools(server_name)` untuk memeriksa skema parameter tool.
   - Panggil `agy_mcp_call_tool(server_name, tool_name, arguments_json)` untuk mengeksekusi tool MCP tersebut secara langsung.
4. **Verifikasi Sebelum Melapor:**
   - Selalu verifikasi hasil perubahan kode/perintah dengan `agy_run_command` (misal menjalankan test, build, atau `npx tsc --noEmit`) dan laporkan hanya fakta yang benar-benar terlihat di output.

---

## 📋 Katalog Alat `agy-omni` MCP (28 Tools)

### 1. Workspace & File (1:1 AGY)
- `agy_list_dir`: Mendaftar isi direktori lokal.
- `agy_find_files`: Mencari file berdasarkan pola glob (`*.tsx`, `*.py`, dll.).
- `agy_grep_search`: Pencarian teks/regex di dalam kode.
- `agy_read_file`: Membaca file dengan nomor baris.
- `agy_write_file`: Membuat atau menimpa file.
- `agy_edit_file`: Mengganti blok teks spesifik secara presisi.

### 2. Terminal & Proses
- `agy_run_command`: Menjalankan perintah PowerShell di direktori mana pun.
- `agy_start_background`: Menjalankan proses latar belakang (dev server, studio) dan mengembalikan PID.
- `agy_list_processes` & `agy_kill_process`: Memantau dan menghentikan proses Windows berdasarkan PID.

### 3. AGY Skills & Plugins
- `agy_list_skills`: Memindai seluruh skill (user, plugin, builtin).
- `agy_read_skill`: Membaca isi `SKILL.md` dan daftar file pendukung skill.
- `agy_list_plugins`: Mendaftar semua plugin terpasang beserta skill, rules, dan MCP-nya.
- `agy_read_plugin_rules`: Membaca berkas aturan `AGENTS.md` milik plugin.

### 4. AGY MCP Proxy (Akses Semua MCP Lokal)
- `agy_list_mcp_servers`: Mendaftar semua server MCP dari `mcp_config.json` & plugin.
- `agy_mcp_list_tools`: Menginspeksi daftar tool dari server MCP lokal mana pun.
- `agy_mcp_call_tool`: Memanggil tool apa pun di server MCP lokal mana pun secara dinamis.
- `agy_mcp_list_resources`: Mendaftar *resources* dari server MCP lokal mana pun.
- `agy_mcp_read_resource`: Membaca isi *resource* URI dari server MCP lokal.

### 5. AGY Memory, Transcripts & Utilities
- `agy_list_memory`: Mendaftar percakapan terbaru di `brain/` beserta artifact dan `knowledge/`.
- `agy_search_memory`: Mencari kata kunci di seluruh file memori (`brain/` & `knowledge/`).
- `agy_read_transcript`: Membaca N entri terakhir dari `transcript.jsonl` percakapan AGY.
- `agy_list_plugin_accounts`: Mengecek status konfigurasi kredensial (`.env`) plugin terpasang.
- `agy_fetch_url`: Mengambil respons teks/JSON dari endpoint `localhost` maupun URL HTTP/HTTPS.
- `agy_get_clipboard` & `agy_set_clipboard`: Membaca dan menyalin teks ke clipboard Windows.
- `agy_system_info`: Menampilkan info OS, versi Python/Node/Git, dan sisa ruang disk.
- `agy_write_scratch`: Menulis file sementara langsung ke `~/.gemini/antigravity/scratch/`.
