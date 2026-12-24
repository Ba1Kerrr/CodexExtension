---
name: plugin-workbench
description: Create or review Codex plugins, add entries to a repository marketplace, and validate package structure and distribution.
---

Read the repository's marketplace manifest and follow the existing package layout. Preserve stable plugin identifiers.

For a new skill, add a root plugin.json and a skills/<name>/SKILL.md with name and description in its front matter. Add an MCP configuration only when the plugin needs an external tool. Explain the transport, authentication and permissions in its documentation. Keep credentials and machine-specific paths outside published manifests.

Place the package under plugins/<name> so catalog/build.py discovers it. Generate and check the marketplace manifest using the repository documentation. Verify discovery and installation in a separate Codex profile where possible. Report discovery, installation, and live tool validation separately.
