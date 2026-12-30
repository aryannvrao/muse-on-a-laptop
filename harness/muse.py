"""Muse agent. Run `muse` in a folder to chat, or `muse -p "task"` for one task.

Commands while chatting:
  /undo    take back Muse's last file change
  /new     start a fresh conversation
  /stats   speed and usage
  /lessons what earlier sessions learned in this folder; /forget deletes it
  /stop    close and free the memory (otherwise the engine frees it after 20 minutes)
  /exit    close
Ctrl+C stops the current answer."""
import argparse, json, msvcrt, os, re, signal, sys, threading, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import engine as eng
from agent import Agent
from extra import Extra
from lessons import Lessons
from tools import Tools

DIM, RED, GREEN, BLUE, YELLOW, OFF = ("\x1b[2m", "\x1b[31m", "\x1b[32m", "\x1b[36m", "\x1b[33m", "\x1b[0m") if sys.stdout.isatty() else ("",) * 6


class Screen:
    def __init__(self, show_thinking=True, interactive=True):
        self.think, self.interactive, self.mode, self.always, self.lock = show_thinking, interactive, None, set(), threading.Lock()
        self.stop = threading.Event()

    def switch(self, mode):
        if self.mode != mode:
            if self.mode in ("think", "text"):
                print(OFF)
            self.mode = mode

    def on(self, kind, text):
        if kind in ("think", "text"):
            if kind == "think" and not self.think:
                return
            self.switch(kind)
            print(f"{DIM if kind == 'think' else ''}{text}{OFF}", end="", flush=True)
        elif kind == "run":
            self.switch(kind)
            print(f"{BLUE}> {short(text, 150)}{OFF}", flush=True)
        elif kind in ("result", "failed"):
            self.switch(kind)
            rows = text.strip().split("\n")
            print(f"{RED if kind == 'failed' else DIM}  {short(rows[-1] if kind == 'failed' else rows[0], 140)}{f'  (+{len(rows) - 1} lines)' if len(rows) > 1 else ''}{OFF}", flush=True)
        elif kind == "note":
            self.switch(kind)
            print(f"{YELLOW}[{text}]{OFF}", flush=True)
        elif kind == "step":
            self.switch(kind)

    def ask(self, reason, detail):
        if not self.interactive:
            return False
        with self.lock:
            if reason in self.always:
                return True
            self.switch("ask")
            detail = re.sub(r"[^\x20-\x7e\n\t\u00a0-\uffff]", lambda m: repr(m[0])[1:-1], str(detail)).replace("\n", "\n  ")  # nothing may hide on the screen
            print(f"\a{YELLOW}Muse wants to do something that {reason}:{OFF}\n  {detail}")
            try:
                a = read_line("Allow? [y] yes  [n] no  [a] always in this session: ", self.stop).strip().lower()
            except (EOFError, KeyboardInterrupt):
                return False
            if a in ("a", "always"):
                self.always.add(reason)
            return a in ("y", "yes", "a", "always")


def read_line(question, stop):
    """Like input(), but ends on Ctrl+C and ignores keys that were pressed before the question."""
    if not sys.stdin.isatty():
        return input(question)
    while msvcrt.kbhit():
        msvcrt.getwch()
    print(question, end="", flush=True)
    s = ""
    while not stop.is_set():
        if not msvcrt.kbhit():
            time.sleep(0.05)
            continue
        c = msvcrt.getwch()
        if c in "\r\n":
            print()
            return s
        if c in "\0\xe0":  # arrow and function keys come as two
            msvcrt.getwch()
        elif c == "\b":
            s = s[:-1]
            print("\b \b", end="", flush=True)
        elif c.isprintable():
            s += c
            print(c, end="", flush=True)
    print()
    return ""


def short(s, n):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[:n] + "..."


def build(a, screen, extra=None):
    state = eng.HOME / "sessions" / time.strftime("%Y%m%d-%H%M%S")
    extra = None if a.no_extra else extra or Extra(eng.LM / "mcp.json", eng.HOME / "extra-tools.json")
    tools = Tools(a.folder, state, screen.ask, extra)
    agent = Agent(eng.Engine(a.port), tools, state, a.think, screen.on, a.minutes, a.steps, a.plain, eng.CTX, a.temperature, lessons=None if a.plain else Lessons(a.folder, eng.HOME))
    screen.stop = agent.stop
    return agent


def run(agent, text):
    """Work in a second thread so that Ctrl+C always gets through."""
    box = {}

    def go():
        try:
            box["r"] = agent.ask(text)
        except Exception as e:
            box["e"] = e
    w = threading.Thread(target=go, daemon=True)
    old = signal.signal(signal.SIGINT, lambda *_: agent.stop.set())
    w.start()
    while w.is_alive():
        w.join(0.2)
    signal.signal(signal.SIGINT, old)
    if "e" in box:
        raise box["e"]
    return box["r"]


def line(r):
    speed = r["written"] / r["model_s"] if r["model_s"] else 0
    return f"{r['seconds']:.0f} s, {r['steps']} steps, {r['calls']} tool calls, {r['written']} tokens written, {r['read']} read, {r['reused']} reused, {speed:.1f} tokens/s overall"


def main():
    p = argparse.ArgumentParser(prog="muse", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-p", "--prompt", help="do one task and exit; actions that need an OK are refused")
    p.add_argument("-f", "--folder", default=".", help="work folder")
    p.add_argument("--think", choices=["low", "medium", "high", "xhigh"], default="xhigh", help="how long Muse may think; it is also asked to think efficiently")
    p.add_argument("--hide-thinking", action="store_true")
    p.add_argument("--minutes", type=float, default=0, help="time limit per task")
    p.add_argument("--steps", type=int, default=80)
    p.add_argument("--temperature", type=float)
    p.add_argument("--port", type=int, default=eng.PORT)
    p.add_argument("--no-extra", action="store_true", help="without the tools from LM Studio")
    p.add_argument("--plain", action="store_true", help="bash only, without checks (for comparisons)")
    p.add_argument("--json", action="store_true", help="with -p: print the result as JSON")
    p.add_argument("--stop", action="store_true", help="stop the engine and free its memory")
    a = p.parse_args()
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    os.system("")  # colours in older Windows terminals
    if a.stop:
        print("Engine stopped." if eng.Engine(a.port).down() else "No engine of mine was running.")
        return
    screen = Screen(not a.hide_thinking, a.prompt is None)
    if a.json:
        screen.on = lambda *_: None
    agent = build(a, screen)
    try:
        if not a.json:
            print(f"{DIM}starting Muse...{OFF}", flush=True)
        took = agent.engine.up()
        agent.context = eng.CTX  # the engine chose it when it started
        how = agent.prime()
        if not a.json:
            print(f"{DIM}ready ({took:.0f} s, start prompt {how}). Folder: {agent.tools.root}{OFF}")
        if a.prompt is not None:
            r = run(agent, a.prompt)
            print(json.dumps(r, ensure_ascii=False) if a.json else f"\n{DIM}{r['how']}: {line(r)}{OFF}")
            sys.exit(0 if r["how"] == "done" else 1)
        print("Type a task. /exit closes, Ctrl+C stops an answer.")
        while True:
            try:
                text = input(f"\n{GREEN}you>{OFF} ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not text:
                continue
            if text in ("/exit", "/quit", "/stop"):
                if text == "/stop":
                    agent.engine.down()
                break
            if text == "/undo":
                print(agent.tools.undo() or "nothing to take back")
            elif text == "/stats":
                print(line({"seconds": agent.stats["model_s"] + agent.stats["tool_s"], **agent.stats}))
            elif text == "/lessons":
                print(agent.lessons and agent.lessons.text() or "nothing yet")
            elif text == "/forget":
                if agent.lessons:
                    agent.lessons.forget()
                print("The lessons for this folder are gone.")
            elif text == "/new":
                agent.tools.close()
                agent = build(a, screen, agent.tools.extra)
                agent.prime()
                print("New conversation.")
            elif text.startswith("/"):
                print(__doc__)
            else:
                try:
                    agent.engine.up()  # it may have been closed in the meantime
                    agent.context = eng.CTX
                    r = run(agent, text)
                except Exception as e:  # keep the conversation
                    screen.switch(None)
                    print(f"{RED}{type(e).__name__}: {e}{OFF}\nThe conversation is still here: write \"go on\" to try again, or /new to start over.")
                    continue
                screen.switch(None)
                print(f"{DIM}{r['how']}: {line(r)}{OFF}")
    except eng.EngineError as e:
        print(f"{RED}{e}{OFF}")
        sys.exit(1)
    finally:
        agent.tools.close()
        if agent.tools.extra:
            agent.tools.extra.close()


if __name__ == "__main__":
    main()
