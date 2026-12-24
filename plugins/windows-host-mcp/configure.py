import argparse
import os
import re
import secrets
import shutil
import tempfile
import tomllib
from pathlib import Path

import pythoncom
from win32com.shell import shell, shellcon

from server import ROOT, URL


def write_once(path, text):
    try:
        with path.open("x", encoding="utf-8") as file:
            file.write(text)
    except FileExistsError:
        pass


def codex_config_path():
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"


def existing_token():
    config = codex_config_path()
    if not config.is_file():
        return None
    entry = tomllib.loads(config.read_text(encoding="utf-8-sig")).get(
        "mcp_servers", {}).get("windows_host", {})
    if entry.get("url") == URL:
        authorization = entry.get("http_headers", {}).get("Authorization", "")
        match = re.fullmatch(r"Bearer ([a-zA-Z0-9_-]{32,})", authorization)
        if match:
            return match[1]
    return None


def register(snippet, entry):
    file = codex_config_path()
    directory = file.parent
    directory.mkdir(parents=True, exist_ok=True)
    content = file.read_text(encoding="utf-8-sig") if file.exists() else ""
    existing = tomllib.loads(content).get("mcp_servers", {}).get("windows_host")
    if existing is not None:
        if existing == entry:
            return
        raise RuntimeError(f"Existing windows_host configuration in {file}; see codex-mcp.toml")
    combined = content.rstrip() + "\n\n" + snippet
    tomllib.loads(combined)
    if file.exists():
        backup = directory / "config.toml.before-windows-host"
        if not backup.exists():
            shutil.copyfile(file, backup)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory,
                                     delete=False) as temporary:
        temporary.write(combined)
    try:
        os.replace(temporary.name, file)
    finally:
        Path(temporary.name).unlink(missing_ok=True)


def install_shortcuts():
    pythonw = ROOT / ".venv" / "Scripts" / "pythonw.exe"
    if not pythonw.is_file():
        raise FileNotFoundError(pythonw)
    launcher = ROOT / "launcher.py"
    shortcuts = (
        (shellcon.CSIDL_PROGRAMS, "ChatGPT Host MCP", "--launch"),
        (shellcon.CSIDL_STARTUP, "ChatGPT Host MCP Monitor", "--stay"),
    )
    for folder_id, name, mode in shortcuts:
        folder = Path(shell.SHGetFolderPath(0, folder_id, None, 0))
        link = pythoncom.CoCreateInstance(
            shell.CLSID_ShellLink, None, pythoncom.CLSCTX_INPROC_SERVER, shell.IID_IShellLink
        )
        link.SetPath(str(pythonw))
        link.SetArguments(f'"{launcher}" {mode}')
        link.SetWorkingDirectory(str(ROOT))
        link.QueryInterface(pythoncom.IID_IPersistFile).Save(str(folder / f"{name}.lnk"), False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--register", action="store_true")
    parser.add_argument("--shortcuts", action="store_true")
    args = parser.parse_args()
    for name in ("connections", ".env"):
        source = ROOT / ("connections.example.json" if name == "connections" else ".env.example")
        target = ROOT / ("connections.json" if name == "connections" else ".env")
        write_once(target, source.read_text(encoding="utf-8"))
    path = ROOT / "local-token"
    if not path.exists():
        token = existing_token() if args.register else None
        write_once(path, (token or secrets.token_urlsafe(32)) + "\n")
    token = path.read_text(encoding="ascii").strip()
    if not token or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for char in token):
        raise ValueError("Invalid local-token file")
    snippet = (
        '[mcp_servers.windows_host]\n'
        f'url = "{URL}"\n'
        'startup_timeout_sec = 20\n'
        'tool_timeout_sec = 60\n'
        f'http_headers = {{ Authorization = "Bearer {token}" }}\n'
    )
    (ROOT / "codex-mcp.toml").write_text(snippet, encoding="utf-8")
    if args.register:
        register(snippet, tomllib.loads(snippet)["mcp_servers"]["windows_host"])
    if args.shortcuts:
        install_shortcuts()


if __name__ == "__main__":
    main()
