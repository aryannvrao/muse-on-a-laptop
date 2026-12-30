"""The harness's job.py for Linux, used only in the Kaggle lab."""
import os, resource, shutil, signal, subprocess


def program(name):
    return name if os.path.isabs(name) and os.path.isfile(name) else shutil.which(name)


class Job:
    def __init__(self, args, out, cwd, env, pipes=False, memory=0):
        limit = (lambda: resource.setrlimit(resource.RLIMIT_AS, (memory, memory))) if memory else None
        self.p = subprocess.Popen(args, stdout=subprocess.PIPE if pipes else out, stderr=subprocess.DEVNULL if pipes else subprocess.STDOUT,
                                  stdin=subprocess.PIPE if pipes else subprocess.DEVNULL, cwd=cwd, env=env, start_new_session=True, preexec_fn=limit)
        self.open = True

    def active(self):
        n, all_ = 0, [d for d in os.listdir("/proc") if d.isdigit()]
        if not all_ and self.open:  # a room without /proc: is anything of the group left?
            self.p.poll()
            try:
                os.killpg(self.p.pid, 0)
                return 1
            except (ProcessLookupError, PermissionError):
                return 0
        for d in all_:
            try:
                state, _, group = open(f"/proc/{d}/stat").read().rsplit(")", 1)[1].split()[:3]
                n += int(group) == self.p.pid and state != "Z"
            except (OSError, ValueError):
                pass
        return n if self.open else 0

    def kill(self):
        self.release()
        try:
            self.p.wait(10)
        except subprocess.TimeoutExpired:
            pass

    def release(self):
        if self.open:
            self.open = False
            try:
                os.killpg(self.p.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
