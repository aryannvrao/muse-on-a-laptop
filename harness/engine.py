"""Starts the Muse engine and streams answers from it."""
import ctypes, hashlib, http.client, json, os, re, socket, subprocess, threading, time, uuid
from pathlib import Path

from job import program

LM = Path.home() / ".lmstudio"
MODELS = LM / "models"
MODEL = Path(os.environ.get("MUSE_GGUF") or MODELS / "AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/Muse-Glimmer-1.5-30B-Uncensored-IQ4_XS.gguf")
HOME = Path(os.environ.get("MUSE_HOME") or Path.home() / ".muse-harness")
OWN = HOME / "engine/llama-server.exe"  # put there by install.py
EXE = Path(os.environ.get("MUSE_EXE") or (OWN if OWN.exists() else LM / "extensions/backends/llama.cpp-win-x86_64-vulkan-avx2-muse-1.0.0/muse/llama-server.exe"))
V2 = (EXE.parent / "muse-2.txt").exists()  # checks guesses as a tree and copies longer pieces; the version in LM Studio does not
V24 = (EXE.parent / "muse-24.txt").exists()  # has four time savers that change no word: weights loaded ahead, joined work steps, 16 rows at once, a faster step in the helper
V25 = (EXE.parent / "muse-25.txt").exists()  # faster in long conversations: text whose weight is below e^-20 of the best is not fetched, and a newer driver path
V26 = (EXE.parent / "muse-26.txt").exists()  # a lane may take over the text of a lane that is still writing: only with this a look into a running thought (peek.py) is cheap
ADD_ON = Path(os.environ.get("MUSE_ADD_ON") or HOME / "add-on.gguf")  # trained add-on: shorter thinking and better use of tools. Without the file Muse is the plain one
ADDED = V24 and ADD_ON.exists()  # older engines are much slower with an add-on
PORT = int(os.environ.get("MUSE_PORT") or 8093)


def graphics_limit():
    """GB of memory Windows lets the graphics chip use, or 0 if unknown."""
    class Desc(ctypes.Structure):
        _fields_ = [("name", ctypes.c_wchar * 128), ("ids", ctypes.c_uint32 * 4), ("own", ctypes.c_size_t), ("system", ctypes.c_size_t), ("shared", ctypes.c_size_t), ("luid", ctypes.c_uint32 * 2)]
    try:
        def call(obj, slot, *args):
            table = ctypes.cast(ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *[ctypes.c_void_p if i else ctypes.c_uint32 for i in range(2 - len(args), 2)])(table[slot])(obj, *args)
        factory, adapter, d = ctypes.c_void_p(), ctypes.c_void_p(), Desc()
        if ctypes.WinDLL("dxgi").CreateDXGIFactory(uuid.UUID("7b7166ec-21c7-44ae-b21a-c9ae321ae369").bytes_le, ctypes.byref(factory)) or call(factory, 7, 0, ctypes.byref(adapter)):
            return 0
        bad = call(adapter, 8, ctypes.byref(d))
        call(adapter, 2); call(factory, 2)
        return 0 if bad else (d.own + d.shared) / 2**30
    except (AttributeError, OSError):
        return 0


def graphics_used():
    """GB of graphics memory that is in use now, by all programs together, or None if unknown."""
    try:
        r = subprocess.run([program("powershell") or "powershell.exe", "-NoProfile", "-NonInteractive", "-Command", r"((Get-Counter '\GPU Adapter Memory(*)\Shared Usage').CounterSamples | Measure-Object CookedValue -Sum).Sum"],
                           capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        return float(r.stdout.strip().replace(",", ".")) / 2**30
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def memory_free():
    """GB of normal memory that programs can still take, or None if unknown. The graphics chip has no memory of its own, so Muse takes it from here too."""
    class Status(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [(n, ctypes.c_uint64) for n in ("total", "free", "page", "page_free", "virtual", "virtual_free", "extended")]
    s = Status(size=ctypes.sizeof(Status))
    try:
        return s.free / 2**30 if ctypes.WinDLL("kernel32").GlobalMemoryStatusEx(ctypes.byref(s)) else None
    except (AttributeError, OSError):
        return None


# How long a conversation can get, in tokens. start() takes the longest one that fits into memory; MUSE_CTX sets a fixed one.
SIZES = (262144, 196608, 131072, 98304, 65536, 49152, 32768)
FIXED = int(os.environ.get("MUSE_CTX") or 0)
CTX = FIXED or SIZES[-1]
PER_TOKEN = 9e3  # bytes; calculated with llama-fit-params: 7,400 up to 64k, 8,500 at 256k, without the helper
LANES = int(os.environ.get("MUSE_LANES") or 1)  # conversations the engine works on at the same time
# Filling graphics memory to the brim resets Intel's driver: the whole screen freezes for a moment. Measured on this laptop (limit 18.1 GB):
# 17.3 GB in total always ran, 17.5 GB failed.
RESERVE = 0.8
RESERVE_NORMAL = 4  # GB of normal memory that stay free for other programs when a longer conversation is chosen. need() is about 3 GB short of what the engine really takes (measured with 4 lanes)


def need(lanes, ctx=None):
    """GB that Muse and the helper take. With several lanes, two tables of the helper move to normal memory (-0.25 GB)."""
    return (0.45 if ADDED else 0) + (16.12 if lanes == 1 else 15.93 + 0.073 * (lanes - 1)) + ((ctx or CTX) - 32768) * PER_TOKEN / 2**30


def longest_that_fits(wanted, used):
    """Tokens for the conversation. It comes before the lanes: two lanes are enough for helpers."""
    limit, free = graphics_limit(), memory_free()
    if FIXED or not limit or used is None or free is None:
        return FIXED or SIZES[-1]
    room = min(limit - RESERVE - used, free - RESERVE_NORMAL)
    return next((n for n in SIZES if room >= need(min(wanted, 2), n)), SIZES[-1])


def lanes_that_fit(wanted, used):
    limit = graphics_limit()
    if not limit or used is None:
        return 1
    room = limit - RESERVE - used
    if room < need(min(wanted, 2)):
        raise EngineError(f"Muse was not started: it needs {need(min(wanted, 2)):.1f} GB of graphics memory, and other programs use {used:.1f} of {limit:.1f} GB. Starting anyway could freeze the screen. Close some programs (browser windows, games, video) and try again.")
    return next((n for n in range(wanted, 1, -1) if room >= need(n)), 1)


EXTRA = 8192  # tokens for the other lanes, which share the memory with the conversation
NO_DATE = {"current_date": ""}  # the format puts today's date at the very top: after midnight every conversation would be read again from the start. The first message names the date
SLEEP_AFTER = 1200  # seconds without use before the engine gives its memory back


class EngineError(Exception):
    pass


class Crashed(EngineError):
    pass


def helper_model():
    found = sorted(MODELS.glob("*/*/**/dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf"))
    return found[0] if found else None


def loaded_in_lmstudio():
    lms = LM / "bin/lms.exe"
    try:
        r = subprocess.run([str(lms) if lms.exists() else program("lms") or "lms.exe", "ps"], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=20)
        return "muse-glimmer" in r.stdout.lower()
    except (OSError, subprocess.TimeoutExpired):
        return False


class Engine:
    can_cut = V2  # can take old text out of its memory, see Agent.forget

    def __init__(self, port=PORT, lane=0):
        self.port, self.lane = port, lane  # lane: which of the engine's conversations; the laptop has one
        self.running = None  # the engine's name for the answer that arrives now

    def request(self, method, path, body=None, timeout=5):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            c.request(method, path, json.dumps(body) if body is not None else None, {"Content-Type": "application/json"})
            r = c.getresponse()
            return r.status, r.read().decode("utf-8", "replace")
        finally:
            c.close()

    def status(self):
        """200 when ready, 503 while Muse is loading, None when nothing runs."""
        try:
            return self.request("GET", "/health")[0]
        except (OSError, http.client.HTTPException):
            return None

    def healthy(self):
        return self.status() == 200

    def wait(self, t, p=None):
        """Until the engine is ready. p is the process if we started it."""
        gone = 0
        while True:
            now = self.status()
            if now == 200:
                return
            gone = gone + 1 if now is None and (p is None or p.poll() is not None) else 0
            if gone > 3:
                raise Crashed(f"The engine stopped while starting. Details: {HOME / 'engine.log'}")
            if time.time() - t > 300:
                if p:
                    p.terminate()
                raise EngineError("The engine did not start within 5 minutes.")
            time.sleep(0.5)

    def asleep(self):
        """After SLEEP_AFTER seconds without work the engine forgets every conversation and gives its memory back."""
        try:
            return bool(json.loads(self.request("GET", "/props")[1])["is_sleeping"])
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
            return False

    def owner(self):
        """Process number of the program that listens on our port."""
        r = subprocess.run([program("netstat") or "netstat.exe", "-ano", "-p", "TCP"], capture_output=True, text=True, errors="replace")
        m = re.search(rf"127\.0\.0\.1:{self.port}\s+0\.0\.0\.0:0\s+\S+\s+(\d+)", r.stdout)
        return m[1] if m else None

    def up(self):
        """Start the engine unless it already runs. Returns the seconds it took."""
        global LANES
        t = time.time()
        try:
            self.start()
        except Crashed:  # seen once after the laptop had slept: Intel's driver gave up, and the next start worked
            LANES = 1
            self.start(longest=False)
        return time.time() - t

    def running_lanes(self):
        """An engine that another window started may have fewer lanes than we would have asked for, and another length of conversation."""
        global LANES, CTX
        try:
            props = json.loads(self.request("GET", "/props")[1])
            slots = int(props["total_slots"])
            LANES = min(LANES, slots)
            CTX = int(props["default_generation_settings"]["n_ctx"]) - (EXTRA if slots > 1 else 0)
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
            LANES = 1

    def start(self, longest=True):
        global LANES, CTX
        now = self.status()
        if now:  # it runs already, or another window is starting it right now
            if now != 200:
                self.wait(time.time())
            return self.running_lanes()
        if not EXE.exists():
            raise EngineError(f"The Muse engine is missing: {EXE}")
        if loaded_in_lmstudio():
            raise EngineError("Muse is loaded in LM Studio, and two copies don't fit in memory. Eject it there first, then start again.")
        used = graphics_used()
        CTX = longest_that_fits(LANES, used) if longest else FIXED or SIZES[-1]
        LANES = lanes_that_fit(LANES, used)
        HOME.mkdir(parents=True, exist_ok=True)
        (HOME / "saved").mkdir(exist_ok=True)
        args = [str(EXE), "-m", str(MODEL), "--host", "127.0.0.1", "--port", str(self.port), "--no-webui", "--jinja", "-ngl", "999", "--no-host",
                "--parallel", str(LANES), *(["--kv-unified"] if LANES > 1 or V2 else []), "--ctx-size", str(CTX + (EXTRA if LANES > 1 else 0)), "--flash-attn", "on", "--batch-size", "512" if LANES == 1 else "256", "--ubatch-size", "512",
                "--cache-type-k", "q8_0", "--cache-type-v", "q8_0", "--cache-ram", "0", "--ctx-checkpoints", os.environ.get("MUSE_CHECKPOINTS") or "4", "--load-mode", "mmap", "--threads", "6",
                "--slot-save-path", str(HOME / "saved") + os.sep, "--sleep-idle-seconds", str(SLEEP_AFTER)]
        helper = helper_model()
        if helper:
            args += ["--spec-type", "ngram-mod,draft-dflash2", "--spec-draft-model", str(helper), "--spec-draft-n-max", "15" if V2 else "7", "--spec-draft-n-ubatch", "16" if LANES == 1 else "64", "-ngld", "99"]
            if V2:
                args += ["--spec-ngram-mod-n-match", "8", "--spec-ngram-mod-n-min", "8", "--spec-ngram-mod-n-max", "63"]
        if V2:
            args += ["--cache-reuse", "24"]  # takes text out of the middle of a conversation without reading the rest again
            if LANES > 1:
                args += ["-ctkd", "q8_0", "-ctvd", "q8_0", "-otd", "selector_.*=CPU"]
        if ADDED:
            args += ["--lora", str(ADD_ON)]
        t = time.time()
        env = {**os.environ, "SYCL_CACHE_PERSISTENT": "1", "SYCL_CACHE_DIR": str(EXE.parent / "cache"), "MUSE_SHARE": "1", **({"MUSE_TREE": "8", "MUSE_UNSURE": "0.45", "MUSE_SPELL": "0.35"} if V2 else {}),
               **({"MUSE_AHEAD": "1", "MUSE_CHAIN": "1", "MUSE_ROWS": "1", "MUSE_CONV": "1"} if V24 else {}), **({"MUSE_BLOCK": "4096", "MUSE_FAR": "20", "MUSE_ATTN": "32", "SYCL_UR_USE_LEVEL_ZERO_V2": "1"} if V25 else {}), **({"MUSE_SHARE_BUSY": "80"} if V26 else {}), **({"MUSE_LORA": "1"} if ADDED else {})}
        with open(HOME / "engine.log", "wb") as log:
            p = subprocess.Popen(args, stdout=log, stderr=log, stdin=subprocess.DEVNULL, env=env, cwd=str(EXE.parent),
                                 creationflags=(subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else 0)
        pid = HOME / "engine.pid"
        old = pid.read_text() if pid.exists() else ""
        pid.write_text(str(p.pid))
        try:
            self.wait(t, p)
        finally:
            if p.poll() is not None and old:  # another window was faster; its engine is the one that runs
                pid.write_text(old)
        if p.poll() is not None:
            self.running_lanes()

    def down(self):
        """Stop the engine this harness started, and no other program."""
        f = HOME / "engine.pid"
        pid = f.read_text().strip() if f.exists() else None
        if not pid or self.owner() != pid:
            return False
        subprocess.run([program("taskkill") or "taskkill.exe", "/PID", pid, "/F"], capture_output=True)
        f.unlink(missing_ok=True)
        return True

    # The start prompt is the same in every session, so its processed form is kept on disk.
    def start_key(self, messages, tools, effort):
        raw = json.dumps([messages[0], tools, effort, str(MODEL), str(EXE), CTX] + ([ADD_ON.stat().st_size, int(ADD_ON.stat().st_mtime)] if ADDED else []), sort_keys=True)
        return "start-" + hashlib.sha256(raw.encode()).hexdigest()[:16] + ".bin"

    def slot(self, action, name=None, timeout=60):
        try:
            if ADDED and action == "restore":  # a fresh engine does not know yet that this lane uses the add-on, and would throw the restored text away at the next message
                self.request("POST", "/completion", {"prompt": "x", "n_predict": 0, "id_slot": self.lane}, timeout)
            code, _ = self.request("POST", f"/slots/{self.lane}?action={action}", {"filename": name} if name else {}, timeout)
            return code == 200
        except (OSError, http.client.HTTPException):
            return False

    def end_thought(self):
        """Muse ends the thought that runs now and goes on with what it has, as at the limit."""
        try:
            return bool(self.running) and bool(json.loads(self.request("POST", "/v1/chat/completions/control", {"id": self.running, "action": "reasoning_end"})[1]).get("success"))
        except (OSError, http.client.HTTPException, ValueError):
            return False

    def chat(self, messages, tools=None, effort="high", max_tokens=6000, think_max=3000, temperature=None, on=lambda kind, text: None, stop=None):
        """One model turn. Returns {message, finish, timings, seconds}."""
        body = {"messages": messages, "stream": True, "max_tokens": max_tokens, "cache_prompt": True, "id_slot": self.lane,
                "reasoning_format": "auto", "reasoning_budget_tokens": think_max,
                "reasoning_budget_message": " I have thought long enough; now the next step.", "reasoning_control": True,
                "chat_template_kwargs": {"reasoning_effort": effort, **NO_DATE}, "timings_per_token": False}
        if tools:
            body |= {"tools": tools, "tool_choice": "auto", "parallel_tool_calls": True}
        if temperature is not None:
            body["temperature"] = temperature
        t = time.time()
        text, think, calls, finish, timings = [], [], {}, None, {}
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=max(900, CTX // 50))  # nothing arrives while Muse reads, about 100 tokens/s
        done, sock = threading.Event(), []

        def watch():  # closing the connection makes the engine stop at once
            while not done.wait(0.1):
                if stop.is_set():
                    try:
                        socket.close(sock[0].detach())  # shutdown() would not end a wait for the first word
                    except OSError:
                        pass
                    return
        try:
            c.connect()
            sock.append(c.sock)  # http.client may drop its own reference while the answer still arrives
            c.request("POST", "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"})
            if stop is not None:
                threading.Thread(target=watch, daemon=True).start()
            r = c.getresponse()
            if r.status != 200:
                raise EngineError(f"engine error {r.status}: {r.read().decode('utf-8', 'replace')[:600]}")
            for raw in r:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                if line[5:].strip() == "[DONE]":
                    break
                d = json.loads(line[5:])
                if "error" in d:
                    raise EngineError(f"engine error: {json.dumps(d['error'])[:600]}")
                timings, self.running = d.get("timings") or timings, d.get("id")
                for ch in d.get("choices", []):
                    finish = ch.get("finish_reason") or finish
                    delta = ch.get("delta", {})
                    if delta.get("reasoning_content"):
                        think.append(delta["reasoning_content"]); on("think", delta["reasoning_content"])
                    if delta.get("content"):
                        text.append(delta["content"]); on("text", delta["content"])
                    for tc in delta.get("tool_calls") or []:
                        e = calls.setdefault(tc.get("index", 0), {"id": "", "name": "", "arguments": ""})
                        f = tc.get("function", {})
                        e["id"] = tc.get("id") or e["id"]
                        e["name"] += f.get("name") or ""
                        e["arguments"] += f.get("arguments") or ""
                        on("call", e["name"])
        except (OSError, http.client.HTTPException, json.JSONDecodeError, ValueError) as ex:
            if not (stop is not None and stop.is_set()):
                raise EngineError(f"lost the engine: {type(ex).__name__}: {ex}") from ex
            finish = "stopped"
        finally:
            self.running = None
            done.set()
            c.close()
        if stop is not None and stop.is_set():
            finish = "stopped"
        m = {"role": "assistant", "content": "".join(text)}
        if think:
            m["reasoning_content"] = "".join(think)
        if calls:
            m["tool_calls"] = [{"id": e["id"] or f"call_{int(t * 1000)}_{i}", "type": "function", "function": {"name": e["name"], "arguments": e["arguments"] or "{}"}} for i, e in sorted(calls.items())]
        return {"message": m, "finish": finish, "timings": timings, "seconds": time.time() - t}
