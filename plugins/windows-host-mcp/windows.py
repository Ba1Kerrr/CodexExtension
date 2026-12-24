import subprocess
from threading import Lock
from uuid import uuid4

import win32api
import win32con
import win32event
import win32job
import win32process


PROCESS_CREATION = Lock()


class Job:
    def __init__(self):
        self.handle = win32job.CreateJobObject(None, "Local\\HostMCP-" + uuid4().hex)
        try:
            limits = win32job.QueryInformationJobObject(
                self.handle, win32job.JobObjectExtendedLimitInformation)
            limits["BasicLimitInformation"]["LimitFlags"] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            win32job.SetInformationJobObject(
                self.handle, win32job.JobObjectExtendedLimitInformation, limits)
        except BaseException:
            self.handle.Close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.handle.Close()

    def start(self, args, cwd, stdin, stdout, stderr, command_line=None):
        startup = win32process.STARTUPINFO()
        startup.dwFlags = win32con.STARTF_USESTDHANDLES
        handles = [(stdin, "hStdInput"), (stdout, "hStdOutput"), (stderr, "hStdError")]
        with PROCESS_CREATION:
            try:
                for handle, name in handles:
                    win32api.SetHandleInformation(handle, win32con.HANDLE_FLAG_INHERIT, 1)
                    setattr(startup, name, handle)
                process, thread, _, _ = win32process.CreateProcess(
                    args[0], command_line or subprocess.list2cmdline(args), None, None, True,
                    win32con.CREATE_SUSPENDED | win32con.CREATE_NO_WINDOW,
                    None, str(cwd), startup,
                )
            finally:
                for handle, _ in handles:
                    win32api.SetHandleInformation(handle, win32con.HANDLE_FLAG_INHERIT, 0)
        try:
            win32job.AssignProcessToJobObject(self.handle, process)
            win32process.ResumeThread(thread)
        except BaseException:
            win32api.TerminateProcess(process, 1)
            process.Close()
            raise
        finally:
            thread.Close()
        return process


def exited(process, milliseconds):
    return win32event.WaitForSingleObject(process, milliseconds) == win32event.WAIT_OBJECT_0
