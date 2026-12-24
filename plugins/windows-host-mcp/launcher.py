import argparse
import logging
import msvcrt
import os
import subprocess
import sys
import time

import psutil
import win32api
import win32event
import winerror
import win32ts

from database import ROOT
from windows import Job, exited

APP_ID = "OpenAI.Codex_2p2nqsd0c76g0!App"
LOG = ROOT / "launcher.log"


def chatgpt_running():
    session = win32ts.ProcessIdToSessionId(os.getpid())
    for proc in psutil.process_iter(["name", "exe"]):
        if (proc.info["name"] or "").lower() != "chatgpt.exe":
            continue
        path = (proc.info["exe"] or "").lower().replace("/", "\\")
        if "\\windowsapps\\openai.codex_" not in path:
            continue
        try:
            if win32ts.ProcessIdToSessionId(proc.pid) == session:
                return True
        except win32api.error:
            continue
    return False


def serve_while_open():
    read_fd, write_fd = os.pipe()
    with Job() as job, open(LOG, "ab", buffering=0) as log:
        output = msvcrt.get_osfhandle(log.fileno())
        try:
            executable = ROOT / ".venv" / "Scripts" / "python.exe"
            process = job.start([str(executable), "-u", str(ROOT / "server.py")],
                                ROOT, msvcrt.get_osfhandle(read_fd), output, output)
        except BaseException:
            os.close(write_fd)
            raise
        finally:
            os.close(read_fd)
        try:
            while not exited(process, 500):
                if not chatgpt_running():
                    return
            logging.error("MCP server exited before ChatGPT closed")
        finally:
            os.close(write_fd)
            if not exited(process, 8500):
                logging.warning("MCP shutdown timeout. Closing the Job Object.")
            process.Close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--launch", action="store_true")
    parser.add_argument("--stay", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(filename=LOG, encoding="utf-8", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    lock = win32event.CreateMutex(None, False, r"Local\ChatGPTHostMCP")
    existing = win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS
    try:
        if args.launch:
            subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + APP_ID])
        if existing:
            return
        deadline = time.monotonic() + 30
        while args.stay or time.monotonic() < deadline:
            if chatgpt_running():
                serve_while_open()
                if not args.stay:
                    return
                while chatgpt_running():
                    time.sleep(1)
            time.sleep(0.5)
        logging.error("ChatGPT did not start")
    except Exception:
        logging.exception("Launcher failed")
        raise
    finally:
        lock.Close()


if __name__ == "__main__":
    main()
