import asyncio
import base64
import ctypes
import hmac
import json
import msvcrt
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from ctypes import wintypes
from pathlib import Path
from typing import Literal

import uvicorn
import win32process
from mcp.server.fastmcp import FastMCP
from starlette.responses import Response

import database
from windows import Job, exited

ROOT = database.ROOT
HOST = "127.0.0.1"
PORT = 18745
URL = f"http://{HOST}:{PORT}/mcp"
APP = FastMCP("Windows Host", host=HOST, port=PORT, stateless_http=True)
APPROVAL = threading.Lock()
STOPPING = threading.Event()
OUTPUT_LIMIT = 65536


def approve(operation, details):
    if STOPPING.is_set():
        raise RuntimeError("MCP server is shutting down")
    text = json.dumps(details, ensure_ascii=False, default=str)
    if len(text) > 4000:
        raise ValueError("Operation details exceed the local confirmation limit")
    if not APPROVAL.acquire(blocking=False):
        raise ValueError("Another local confirmation is pending")
    try:
        title = f"ChatGPT Host MCP — {operation}"
        response = wintypes.DWORD()
        send = ctypes.WinDLL("wtsapi32.dll", use_last_error=True).WTSSendMessageW
        send.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPCWSTR,
                         wintypes.DWORD, wintypes.LPCWSTR, wintypes.DWORD,
                         wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                         wintypes.BOOL]
        send.restype = wintypes.BOOL
        ok = send(None, 0xFFFFFFFF, title, len(title.encode("utf-16-le")),
                  text, len(text.encode("utf-16-le")), 0x134, 20,
                  ctypes.byref(response), True)
        if STOPPING.is_set():
            raise RuntimeError("MCP server is shutting down")
        if not ok or response.value != 6:
            raise PermissionError("Operation was not approved in the Windows session")
    finally:
        APPROVAL.release()


def bounded(value):
    text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text.encode("utf-8")) > OUTPUT_LIMIT:
        return {"truncated": True, "message": "Result exceeded the output limit; narrow the request."}
    return value


def run(args, cwd, command_line=None):
    with tempfile.TemporaryFile() as output, open(os.devnull, "rb") as stdin:
        with Job() as job:
            process = job.start(args, cwd, msvcrt.get_osfhandle(stdin.fileno()),
                                msvcrt.get_osfhandle(output.fileno()),
                                msvcrt.get_osfhandle(output.fileno()), command_line)
            try:
                if not exited(process, 25000):
                    raise TimeoutError("Process exceeded 25 seconds")
                code = win32process.GetExitCodeProcess(process)
            finally:
                process.Close()
        output.seek(0)
        data = output.read(OUTPUT_LIMIT + 1)
        return {"exit_code": code, "output": data[:OUTPUT_LIMIT].decode("utf-8", "replace"),
                "truncated": len(data) > OUTPUT_LIMIT}


def shell(shell_name, command, cwd):
    directory = Path(cwd).resolve()
    if not directory.is_dir():
        raise ValueError("Working directory does not exist")
    approve("Shell", {"shell": shell_name, "cwd": str(directory), "command": command})
    system = Path(os.environ["SystemRoot"]) / "System32"
    if shell_name == "powershell":
        source = "[Console]::OutputEncoding = [Text.UTF8Encoding]::new(); $ProgressPreference = 'SilentlyContinue';\n" + command
        encoded = base64.b64encode(source.encode("utf-16-le")).decode("ascii")
        exe = system / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        return run([str(exe), "-NoLogo", "-NoProfile", "-NonInteractive",
                    "-EncodedCommand", encoded], directory)
    exe = str(system / "cmd.exe")
    args = [exe, "/d", "/s", "/c"]
    return run(args, directory, subprocess.list2cmdline(args) + ' "chcp 65001 >nul & ' + command + '"')


@APP.tool()
async def host_shell(shell_name: Literal["powershell", "cmd"], command: str, cwd: str) -> dict:
    """Run a Windows command in an existing directory after local approval."""
    return await asyncio.to_thread(shell, shell_name, command, cwd)


def docker_call(action, args, cwd):
    docker = shutil.which("docker.exe")
    if not docker:
        raise ValueError("Docker CLI not found in PATH")
    directory = Path(cwd).resolve()
    if not directory.is_dir():
        raise ValueError("Working directory does not exist")
    approve("Docker", {"cwd": str(directory), "argv": [action, *args]})
    return run([docker, action, *args], directory)


@APP.tool()
async def docker(
    action: Literal["ps", "inspect", "logs", "container", "image", "images", "pull",
                    "build", "run", "start", "stop", "restart", "rm", "rmi", "compose"],
    args: list[str], cwd: str,
) -> dict:
    """Call Docker on the current host context. Pass each CLI argument as one list item."""
    return await asyncio.to_thread(docker_call, action, args, cwd)


@APP.tool()
def database_profiles() -> dict[str, str]:
    """List configured profile names and engines."""
    return {name: config["engine"] for name, config in database.profiles().items()
            if config.get("enabled", True)}


def execute_sql(profile, statement, params, limit):
    config = database.get_profile(profile)
    if config["engine"] not in database.SQL or not 1 <= limit <= 500:
        raise ValueError("Select a SQL profile and a row limit between 1 and 500")
    approve("SQL", {"profile": profile, "statement": statement, "params": params})
    return bounded(database.sql(config, statement, params, limit))


@APP.tool()
async def database_sql(profile: str, statement: str,
                       params: list | dict | None = None, limit: int = 100) -> list | dict:
    """Execute SQL, including writes. Uses driver-native placeholders and commits on success."""
    return await asyncio.to_thread(execute_sql, profile, statement, params, limit)


def execute_nosql(profile, command):
    config = database.get_profile(profile)
    engine = config["engine"]
    if not command or not (
        (engine == "mongodb" and isinstance(command, dict))
        or (engine == "redis" and isinstance(command, list))
    ):
        raise ValueError("Provide a MongoDB command object or a Redis argument list")
    approve(engine, {"profile": profile, "command": command})
    return bounded(database.nosql(config, command))


@APP.tool()
async def database_command(profile: str, command: dict | list[str | int | float]) -> dict:
    """Run a MongoDB database command (Extended JSON object) or a Redis command (argument list)."""
    return {"result": await asyncio.to_thread(execute_nosql, profile, command)}


def authenticated(app, token):
    expected = b"Bearer " + token.encode("ascii")

    async def dispatch(scope, receive, send):
        if scope["type"] == "http":
            headers = dict(scope["headers"])
            if headers.get(b"origin") or not hmac.compare_digest(
                headers.get(b"authorization", b""), expected
            ):
                await Response(status_code=403)(scope, receive, send)
                return
        await app(scope, receive, send)

    return dispatch


def main():
    token = (ROOT / "local-token").read_text(encoding="ascii").strip()
    if len(token) < 32:
        raise ValueError("Invalid local token; run Install.ps1")
    app = authenticated(APP.streamable_http_app(), token)
    server = uvicorn.Server(uvicorn.Config(
        app, host=HOST, port=PORT, access_log=False, timeout_graceful_shutdown=6,
        proxy_headers=False,
    ))

    def watch_parent():
        sys.stdin.buffer.read(1)
        STOPPING.set()
        server.should_exit = True

    threading.Thread(target=watch_parent, daemon=True).start()
    server.run()
    if not server.started and not server.should_exit:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
