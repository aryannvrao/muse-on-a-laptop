"""Runs a program so that everything it starts can be stopped with it."""
import ctypes, os, subprocess
from ctypes import wintypes as w
from pathlib import Path


class Limits(ctypes.Structure):
    _fields_ = [("times", ctypes.c_int64 * 2), ("flags", w.DWORD), ("sizes", ctypes.c_size_t * 2), ("active", w.DWORD), ("affinity", ctypes.c_size_t),
                ("priority", w.DWORD), ("scheduling", w.DWORD), ("io", ctypes.c_uint64 * 6), ("memory", ctypes.c_size_t * 4)]


k = ctypes.WinDLL("kernel32", use_last_error=True)
k.CreateJobObjectW.restype = w.HANDLE
k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
k.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
k.CloseHandle.argtypes = [w.HANDLE]
k.QueryInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.c_void_p]
resume = ctypes.WinDLL("ntdll").NtResumeProcess
resume.argtypes = [w.HANDLE]
SUSPENDED, KILL_ON_CLOSE, EXTENDED, MEMORY, COUNT = 0x4, 0x2000, 9, 0x200, 0x8


def program(name):
    """Full path of an installed program, or None. Never one from the current folder, where Windows looks first."""
    ends = [e for e in os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").lower().split(";") if e]
    tries = [name] if Path(name).suffix.lower() in ends else [name + e for e in ends]
    if os.path.isabs(name):
        return next((t for t in tries if os.path.isfile(t)), None)
    for d in os.environ.get("PATH", "").split(os.pathsep):
        for t in tries:
            if os.path.isabs(d) and os.path.isfile(os.path.join(d, t)):
                return os.path.join(d, t)
    return None


class Job:
    def __init__(self, args, out, cwd, env, pipes=False, memory=0):
        self.h = k.CreateJobObjectW(None, None)
        limits = Limits(flags=KILL_ON_CLOSE)  # if the harness itself is closed, its programs end too
        if memory:  # bytes for all its programs together, and at most two of them (python.exe of a venv starts a second one)
            limits.flags, limits.memory[1], limits.active = KILL_ON_CLOSE | MEMORY | COUNT, memory, 2
        k.SetInformationJobObject(self.h, EXTENDED, ctypes.byref(limits), ctypes.sizeof(limits))
        self.p = subprocess.Popen(args, stdout=subprocess.PIPE if pipes else out, stderr=subprocess.DEVNULL if pipes else subprocess.STDOUT,
                                  stdin=subprocess.PIPE if pipes else subprocess.DEVNULL, cwd=cwd, env=env,
                                  creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW | SUSPENDED)
        k.AssignProcessToJobObject(self.h, int(self.p._handle))
        resume(int(self.p._handle))

    def active(self):
        """How many of its programs still run."""
        info = (w.DWORD * 12)()  # two times as 4 x 64 bit, then page faults, total, active, terminated
        if not self.h or not k.QueryInformationJobObject(self.h, 1, info, ctypes.sizeof(info), None):
            return 0
        return info[10]

    def kill(self):
        if self.h:
            k.TerminateJobObject(self.h, 1)
            self.release()
        try:
            self.p.wait(10)
        except subprocess.TimeoutExpired:
            pass

    def release(self):
        if self.h:
            k.CloseHandle(self.h)
            self.h = None
