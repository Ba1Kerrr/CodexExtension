---
name: windows-host-mcp
description: Help install and use the Windows Host MCP tools for local PowerShell, CMD, Docker, and databases in Codex.
---

Use the `windows_host` MCP tools when the user requests host operations. Pass the intended working directory explicitly for shell and Docker operations. Use `database_profiles` before selecting a database profile and keep database secrets out of chat.

If the tools are unavailable and the user wants to install them, follow the plugin's `README.md`. The user must authorize installation because it writes the local Codex configuration and registers a Windows startup shortcut. The Codex marketplace installs this skill. The Windows installer provisions the MCP service.

Shell, Docker, and database operations prompt for confirmation in the Windows session. If a call is declined, respect that decision.
