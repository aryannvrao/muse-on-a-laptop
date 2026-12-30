"""Compiles and runs C++ programs that people or Muse wrote. Only on Kaggle and Colab. Every program runs as the user nobody: no network (the kernel refuses it), no files to write, no second process, no environment, limits for memory and time."""
import os, re, shutil, subprocess, sys, tempfile, threading
from pathlib import Path
import closed
LIMITS = """import os, resource as R
os.setgroups([]); os.setgid(65534); os.setuid(65534)
for what, much in (("AS", 2 << 30), ("FSIZE", 0), ("NOFILE", 16), ("CORE", 0), ("NPROC", 0), ("STACK", 256 << 20), ("CPU", 60)):
    k = getattr(R, "RLIMIT_" + what); top = R.getrlimit(k)[1]; much = much if top == R.RLIM_INFINITY else min(much, top); R.setrlimit(k, (much, much))
"""
START = [sys.executable, "-I", "-S", "-B", "-c", LIMITS + closed.NO_NET]
ROUGH = re.compile(r"(absolute|relative)[^.]{0,40}error", re.I)


def build(code, folder):
    """-> the program, or None if it does not compile. The compiler, too, works as the user nobody and only in this folder."""
    f = Path(folder); (f / "a.cpp").write_text(code, "utf-8"); os.chmod(f, 0o777)
    try: r = subprocess.run(["g++", "-O2", "-std=c++20", "-w", "-o", "a.out", "a.cpp"], cwd=f, user=65534, group=65534, extra_groups=[], env={"PATH": "/usr/bin:/bin", "TMPDIR": str(f)}, capture_output=True, timeout=90)
    except subprocess.TimeoutExpired: return None
    os.chmod(f, 0o755); return f / "a.out" if r.returncode == 0 else None


def run(program, text, seconds, most=40_000_000):
    """-> ("value", output) | ("slow", "") | ("error N", "")"""
    f = program.with_name("in.txt"); f.write_text(text, "utf-8"); late = threading.Event()
    with open(f, "rb") as given: p = subprocess.Popen([*START, str(program)], stdin=given, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env={}, cwd=program.parent)
    clock = threading.Timer(seconds, lambda: (late.set(), p.kill())); clock.start()
    try: out = p.stdout.read(most + 1)      # a program that prints without end cannot fill the memory
    finally: len(out) > most and p.kill(); p.stdout.close(); code = p.wait(); clock.cancel()
    return ("slow", "") if late.is_set() else ("error too much output", "") if len(out) > most else ("value", out.decode("utf-8", "replace")) if code == 0 else (f"error {code}", "")


def same(got, want, rough):
    A, W = got.lower().split(), want.lower().split()
    if A == W or not rough or len(A) != len(W): return A == W

    def near(x, y):
        try: return x == y or abs(float(x) - float(y)) <= 1e-6 * max(1, abs(float(y)))
        except ValueError: return False
    return all(map(near, A, W))


def judge(task, tests, code):
    """-> (class, why, number of right tests). solved = every test right in time | wrong | slow = never wrong, but too slow | open = no program or it does not compile"""
    d = tempfile.mkdtemp(prefix="cpp-")
    try:
        p = build(code, d) if code else None
        if not p: return "open", "does not compile" if code else "no program", 0
        rough, n, slow = bool(ROUGH.search(" ".join(task.get(k) or "" for k in ("description", "output_format", "note")))), 0, 0
        for t in tests:
            state, got = run(p, t["input"], 2.5 * (task["time_limit"] or 2) + 1)      # the machine is shared: more time than in the contest
            if state == "slow":
                slow += 1
                if slow > 1: return "slow", "", n
            elif state != "value": return "wrong", state, n
            elif not same(got, t["output"], rough): return "wrong", "another answer", n
            else: n += 1
        return ("slow", "", n) if slow else ("solved", "", n)
    finally: shutil.rmtree(d, ignore_errors=True)


def prove():
    """The limits are tried with own small programs before any other program runs. Stops if one of them does not hold."""
    fd, secret = tempfile.mkstemp(); os.close(fd); os.chmod(secret, 0o600)
    head = "#include <bits/stdc++.h>\n#include <sys/socket.h>\n#include <netinet/in.h>\n#include <arpa/inet.h>\n#include <unistd.h>\nusing namespace std;\nint main(){"
    C = {"adds numbers": ("long a,s=0; while(cin>>a) s+=a; cout<<s;", "1 2 3", ("value", "6")), "runs as nobody": ("cout<<getuid();", "", ("value", "65534")), "sees no environment": ("extern char**environ; int n=0; for(char**e=environ;*e;e++) n++; cout<<(n<4);", "", ("value", "1")),
         "has no network": ("int s=socket(AF_INET,SOCK_STREAM,0); cout<<(s<0?\"refused\":\"open\");", "", ("value", "refused")), "cannot start a process": ("cout<<(fork()<0?\"no\":\"yes\");", "", ("value", "no")),
         "cannot write a file": ("ofstream f(\"x.txt\"); f<<\"abc\"; f.flush(); cout<<(f.good()?\"written\":\"no\");", "", ("value", "no")), "cannot read a private file": (f"cout<<(access(\"{secret}\",R_OK)?\"no\":\"yes\");", "", ("value", "no")),
         "cannot take 3 GB": ("volatile size_t n=3ul<<30; volatile char*p=(char*)malloc(n); if(p) p[n/2]=1; cout<<(p?\"taken\":\"no\");", "", ("value", "no")), "cannot print without end": ("for(;;) cout<<\"aaaaaaaaaaaaaaaa\";", "", ("error too much output", "")), "is stopped when it never ends": ("volatile int x=0; for(;;) x++;", "", ("slow", ""))}
    for name, (body, text, want) in C.items():
        d = tempfile.mkdtemp(prefix="cpp-"); p = build(head + body + "}", d); got = run(p, text, 3) if p else ("does not compile", ""); shutil.rmtree(d, ignore_errors=True); print("   ", "ok" if got == want else f"NOT OK {got}", name, flush=True)
        if got != want and not (got[0].startswith("error -") and name in ("cannot write a file", "has no network", "cannot start a process")): raise SystemExit("STOP: a limit does not hold, no program was run")
    print("LIMITS HOLD", flush=True)
