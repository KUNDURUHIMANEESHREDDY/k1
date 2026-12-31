# MCP Setup Ã¢â‚¬â€ Blender + FreeCAD (Task 1)

Project: `presentation/black-mannequin/` Ã¢â‚¬â€ Black Mannequin full figure via MCP.
Date: 2026-12-30
Plan: `.opencode/state/current_plan.md` Task 1.

## Verified versions

| Component | Version | Source |
|---|---|---|
| Blender | 5.3.1 (hash 6dba84d904e6, built <PII type="DATE" id="36"/>) | winget `BlenderFoundation.Blender` (source winget, exact) |
| FreeCAD | 26.3.0 Revision: 20261203 (Git shallow) | `C:\Users\himan\AppData\Local\Programs\FreeCAD 26.3\bin\freecadcmd.exe --version` |
| Python / uvx | 3.11 (uvx at `...\Python\Python311\Scripts\uvx.exe`) (uvx at `...\Python\Python311\Scripts\uvx.exe`) | system |
| mcp-for-blender | 2.7.1 (addon `blender_mcp.py` v2.12, protocol 23) | uvx `mcp-for-blender` (ahujasid/mcp-for-blender) |
| freecad-mcp | 0.1.35 | uvx `freecad-mcp` (neka-nat/freecad-mcp, tag v0.1.35, git HEAD `771b7f1`) |

Blender addon loader check (headless): `ADDON ENABLED: blender_mcp` Ã¢â‚¬â€ loaded successfully on Blender 5.3.1.

## Commands run (exact)

1. `winget install --id BlenderFoundation.Blender --exact --source winget --accept-package-agreements --accept-source-agreements`
   - Result: `Found blender [BlenderFoundation.Blender] Version 5.3.1` Ã¢â€ â€™ `Successfully installed`.
2. `& "...\Python311\Scripts\uvx.exe" mcp-for-blender install-addon`
   - Env: `BLENDERMCP_ADDONS_DIR=C:\Users\himan\AppData\Roaming\Blender Foundation\Blender\5.3\scripts\addons`
   - Result: `blender_mcp.py` (493,871 bytes) installed into the user addons dir.
   - Note: the first run crashed on a `UnicodeEncodeError` while printing the success message
     (cp1252 console vs `\u2192`); setting `PYTHONIOENCODING=utf-8` makes it print and exit 0.
3. `git clone https://github.com/neka-nat/freecad-mcp.git C:\Users\himan\tools\freecad-mcp`
   - Result: repo cloned (HEAD `771b7f1`, branch `main`, working tree clean, version v0.1.35).
     The `git clone` PowerShell wrapper exits 1 by reporting "Cloning into ..." as an error; the clone itself is clean.
4. FreeCAD user Mod dir resolved via freecadcmd.exe console (`FreeCAD.getUserAppDataDir()` + `Mod`):
   `C:\Users\himan\AppData\Roaming\FreeCAD\v26-3\Mod`
   - `addon\FreeCADMCP` copied to `C:\Users\himan\AppData\Roaming\FreeCAD\v26-3\Mod\FreeCADMCP`
     (InitGui.py + rpc_server/ package present; `package.xml` version 0.1.35; InitGui.py at package root).
5. FreeCAD auto-start settings written (documented configuration path, `docs/configuration.md`):
   `C:\Users\himan\AppData\Roaming\FreeCAD\v26-3\freecad_mcp_settings.json`
   - Contents: `{ "remote_enabled": false, "allowed_ips": "127.0.0.1", "auto_start_rpc": true, "auth_token": "", "restricted_mode": false, "project_roots": [] }`
   - RPC will auto-start on next FreeCAD GUI launch. No auth token set (localhost-only default).

## opencode.json changes

- Backup: `C:\Users\himan\.config\opencode\opencode.json.bak`
- Added two MCP servers under `mcp.servers` (existing 8 servers byte/JSON-identical, verified by diff):
  - `blender`: command `["<uvx.exe>", "mcp-for-blender"]`, `enabled: true`, env
    `BLENDER_HOST=127.0.0.1`, `BLENDER_PORT=9876`, `BLENDER_MCP_SAFE_MODE=1`, `DISABLE_TELEMETRY=true`
  - `freecad`: command `["<uvx.exe>", "freecad-mcp"]`, `enabled: true`
- Parse check: `python -c "import json;json.load(open(r'C:/Users/himan/.config/opencode/opencode.json'))"` Ã¢â€ â€™ exit 0.
- SHA256 (after edit): `DD70983C81F950DD8A00EDB65C75A302C103522C2B57058D7BE5FD8C8A93CE24`
- Note: uvx.exe path uses the same doubled-backslash convention as the existing entries in this file.

## Ping / proof status (as of Task 1, no GUI processes running)

| Check | Result |
|---|---|
| Blender `--version` | Blender 5.3.1 (hash 6dba84d904e6) |
| Blender addon headless load | `ADDON ENABLED: blender_mcp` on 5.3.1 |
| `uvx mcp-for-blender` (server boot) | starts, logs `Blender addon on disk is current (protocol 23)`; then `No connection could be made ... target machine actively refused` on 9876 Ã¢â‚¬â€ expected while no Blender GUI runs |
| `uvx freecad-mcp --version` | `freecad-mcp 0.1.35` (server launches from the uvx path) |
| FreeCAD `--version` | FreeCAD 26.3.0 Revision: 20261203 (Git shallow) |
| Port 9876 (Blender MCP socket) | **closed** Ã¢â‚¬â€ connection refused (no Blender GUI) |
| Port 9875 (FreeCAD RPC) | **closed** Ã¢â‚¬â€ connection refused (no FreeCAD GUI) |

## awaiting manual start / OpenCode restart

Do NOT skip these Ã¢â‚¬â€ they are the remaining proof steps.

1. Open Blender 5.3 from the Start Menu (or `"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"`).
2. In Blender: Preferences Ã¢â€ â€™ Add-ons Ã¢â€ â€™ enable **Interface: MCP for Blender** (disable/enable if already present).
3. In the 3D viewport sidebar Ã¢â€ â€™ **MCP for Blender** Ã¢â€ â€™ click **Connect to MCP server** (this starts the socket on 127.0.0.1:9876).
   - Note: the addon refuses to start in headless mode, so a GUI window is required.
4. Verify: `Test-NetConnection -ComputerName 127.0.0.1 -Port 9876` Ã¢â€ â€™ `True`.
5. Open FreeCAD (Start Menu Ã¢â€ â€™ FreeCAD 26.3).
6. Select **MCP Addon** from the workbench list and check the **FreeCAD MCP** toolbar.
   - With `auto_start_rpc: true` set, the RPC server is expected to auto-start on launch.
   - Otherwise click **Start RPC Server** (default listener `127.0.0.1:9875`).
7. Verify: `Test-NetConnection -ComputerName 127.0.0.1 -Port 9875` Ã¢â€ â€™ `True`.
   - Then the XML-RPC ping from an external Python 3.12+ shell:
     `python -c "import socket, xmlrpc.client; socket.setdefaulttimeout(5); s = xmlrpc.client.ServerProxy('http://127.0.0.1:9875'); print(s.ping()); print(s.get_rpc_status())"` (expect `True`).
8. Restart the OpenCode session so it re-reads `opencode.json` (MCP servers are read at startup).

If step 6 shows a workbench-not-found or import error: switch to the **Report View** and look for
`FreeCADMCP` import errors; confirm `InitGui.py` exists directly under the Mod dir
(`%APPDATA%\FreeCAD\v26-3\Mod\FreeCADMCP\InitGui.py`).

## Known limitations (unverified)

- **FreeCAD MCP vs FreeCAD 26.3 compatibility is unverified.** Upstream has been tested against FreeCAD 1.1.3;
  the addon is installed and loads `package.xml` (v0.1.35, workbench `./`) but the GUI workbench, server start,
  and `ping()`/`get_rpc_status()` have NOT been exercised on FreeCAD 26.3 yet. If step 7 fails, that is the exact
  failure to report (error text + port), and the fallback decision (freecadcmd.exe Python-API scripts vs. report)
  belongs to the Coordinator. Do not hand-edit the RPC to force success.
- The Blender addon refuses to start in headless mode; step 3 must be done in the GUI.
- `uvx mcp-for-blender install-addon` may print an `UnicodeEncodeError` (cp1252 console) after actually installing the addon;
  the addon is present on disk Ã¢â‚¬â€ set `PYTHONIOENCODING=utf-8` for a clean exit code.

## Out of scope / invariants

- No modelling, no Task 2/3 work, no edits to K1 canonical files (`requirements/`, `simulation/mujoco/`, `control/`).
- No non-localhost binding, no auth bypass, no safe-mode disable, no telemetry opt-in, no remote-script installer.