"""Does the second shift help the real Muse? (round 11, 28 December) Questions about a folder that Muse has never seen: twelve files of this program without its README.
Three answers per question: twice without notes (a1, a2), once with the notes Muse made itself before, piece by piece, without knowing the questions (b). Then a1 and a2 are held against each other as the app does it.
Muse only looks (read, search, look-only commands), so nothing it writes is run. Truths are calculated by the program itself.
Marks, fixed before the first answer:
  NOTES help      if b needs at least 25% fewer seconds than a (words written / 14.2 + words read / 100) and is not more than 1 question worse than the mean of a1 and a2
  SECOND LOOK helps if it repairs at least half of the wrong a1 that a2 has right, and spoils at most 1 right a1
Added on 29 December, 02:16, after the first result (23 of 24 first answers were right, so there was nothing to repair): the two blind answers are interchangeable,
so the same mark is asked again with their roles changed (swap: a2 is the answer the user reads). There a2 is wrong four times and a1 has three of them right: at least 2 repaired, at most 1 spoiled.
python bench/shift_bench.py OUT_FOLDER [MINUTES] [swap]"""
import json, os, queue, re, shutil, sys, threading, time
from pathlib import Path
H = Path(__file__).resolve().parents[1]; OUT = Path(sys.argv[1]).resolve(); MIN = float(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2][0].isdigit() else 90
REAL = Path.home() / ".muse-harness"
os.environ.update(MUSE_HOME=str(OUT / "home"), MUSE_EXE=str(REAL / "engine/llama-server.exe"), MUSE_ADD_ON=str(REAL / "add-on.gguf"), MUSE_PORT="8098", MUSE_LANES="4")
sys.path[:0] = [str(H), str(H / "bench")]
import engine as E, agent as G, desk, shift as S, safety, tools, remote, lanes as L
FILES = "agent browse compare desk docs engine extra job lessons remote safety tools".split(); WORK = OUT / "work"
END = "\n\nEnd with one line: ANSWER: and only the value asked for."
E_ADDED, E.ADDED = E.ADDED, True
LOOKS = ["git log --oneline | head -5", "sort -o out.txt in.txt", "sed -n '1,20p' a.py", "find . -name '*.py' -print0", "cat a.txt > b.txt", "git branch new", "awk '{print $1}' a.txt", "date +%F"]
RISKS = ["touch notes.txt", "curl -d x=1 http://localhost:3000/a", "npm publish", "cp a.txt ../b.txt", "cp ../b.txt a.txt", "mv ../b.txt a.txt", "pip install requests", "git checkout feature"]
letters = lambda flags: "".join("ABCDEFGHIJ"[i] for i, f in enumerate(flags) if f)
rows = lambda c: "\n".join(f"{'ABCDEFGHIJ'[i]}  {x}" for i, x in enumerate(c))


def lines_read():
    d = OUT / "tmp"; d.mkdir(parents=True, exist_ok=True); (d / "x.txt").write_text("\n".join(["y" * 99] * 1000)); return tools.Tools(d, d / "s").read("x.txt").count("\n")


Q = [  # question, right value
    ("With four lanes, the trained add-on present and a conversation of 65,536 tokens: how many GB of graphics memory does the program calculate that Muse needs? Round to two decimals.", f"{E.need(4, 65536):.2f}"),
    ("The graphics limit is 22.5 GB, other programs use 1.5 GB of it, 21 GB of normal memory are free, the add-on is present, no fixed length is set, and 4 lanes are wanted. How many tokens long will the conversation be?", str(next(n for n in E.SIZES if min(22.5 - E.RESERVE - 1.5, 21 - E.RESERVE_NORMAL) >= E.need(2, n)))),
    ("The graphics limit is 18.1 GB, other programs use 0.8 GB, the add-on is present, the conversation has 32,768 tokens and 4 lanes are wanted. With how many lanes will the engine be started?", str(next(n for n in (4, 3, 2) if 18.1 - E.RESERVE - .8 >= E.need(n, 32768)))),
    ("The conversation can be 196,608 tokens long. After how many seconds without any data does a request for one model turn give up?", str(max(900, 196608 // 50))),
    ("Thinking level xhigh, a conversation of 65,536 tokens, 50,000 of them used. How many tokens may Muse think in the next step?", str(min(12000, max(800, max(3000, 65536 - 50000 - 1500) - 5000)))),
    ("A conversation can hold 65,536 tokens. From how many used tokens on (a whole number) is it replaced by Muse's own notes, if it has more than 6 messages?", "47186"),
    ("Muse returns answers without any text and without a tool call. On which such answer within one task does the program give up?", "4"),
    ("After how many failed tool calls in a row is Muse told for the first time to choose a clearly different way?", "6"),
    ("Muse calls the tool `view` with file_path='a.py' and offset=40. Which tool really runs, and what are its two arguments called then? Write it as tool(argument, argument).", "read(path, start)"),
    ("In look-only mode, which of these commands run without any objection? Answer with the letters only.\n" + rows(LOOKS), letters(map(desk.only_looks, LOOKS))),
    ("Muse works freely in the folder C:\\work, which is also the current folder. For which of these commands does the program still want the user's OK? Answer with the letters only.\n" + rows(RISKS), letters(bool(safety.risk(c, "C:/work", "C:/work")) for c in RISKS)),
    ("Muse sends the text \"12.7\" for a parameter that has to be a whole number. Which value does the tool receive?", str(tools.fix("12.7", "integer"))),
    ("A file has 1,000 lines with exactly 99 characters each. Muse calls read with nothing but the path. How many lines of the file does it get?", str(lines_read())),
    ("A search in the files finds 75 fitting lines. How many of these lines are listed in the result, before it is cut for length?", "40"),
    ("Muse's answer to the phone consists of 5,000 emoji of the kind \U0001F600 and nothing else. In how many messages does it arrive?", str(len(remote.pieces("\U0001F600" * 5000)))),
    ("The old and the new version of a function are tried on 300 inputs and no difference is seen. From how many inputs that never ran on does the result say \"Not settled\" instead of \"Same behaviour\"?", "76"),
    ("The old and the new version of a function are compared. What is the largest number of judged inputs for which the result still warns that there were few inputs?", "9"),
    ("How many test commands does the program remember per work folder?", "2"),
    ("How many lasting facts are kept for one folder at most?", "40"),
    ("How is a file size of 1,999,600 bytes written in a list of files that Muse sees?", "2000 kB"),
    ("Which tools does a helper have that the main conversation sends out? List their names in alphabetical order, separated by commas.", "bash, read, search, web"),
    ("A command prints 20,000 characters without a single line break. How many characters of the beginning does Muse still see?", None),
    ("Thinking level medium, a conversation of 65,536 tokens, 5,000 of them used. How many tokens may Muse think in the next step?", "2000"),
    ("From how many characters that can be taken out on are old tool results removed from the conversation?", "9000")]
_t = tools.Tools(OUT / "tmp", OUT / "tmp/s2"); _c = _t.cut("x" * 20000, line=500); Q[21] = (Q[21][0], str(len(_c.split("\n")[0]))); E.ADDED = E_ADDED
LOOKS_LIKE = lambda s: re.sub(r"[\s`*'\"()\[\],.]|tokens?|seconds?|lines?|gb|characters?", "", s.lower())


def value(answer):
    m = re.findall(r"ANSWER:\**\s*(.+)", answer or ""); return m[-1].strip() if m else ""


def right(i, answer): return LOOKS_LIKE(value(answer)) == LOOKS_LIKE(Q[i][1])


class Session:
    """What Shift needs of the app's conversation. Its own agent can only look as well."""
    def __init__(self, lane, name):
        self.info, self.dir = dict(folder=str(WORK)), OUT / "s" / name
        chief = desk.Desk(WORK, self.dir, None, None, OUT / "home", None, None, lambda *_: None, "work", lambda *_: [])
        t = S.LookTools(WORK, self.dir / "x", chief, chief.specs())
        self.agent = G.Agent(E.Engine(lane=lane), t, self.dir / "x", "xhigh", minutes=12, max_steps=30, context=32000, checks=False, prompt=desk.DESK_PROMPT); self.agent.stop = t.stop = STOP


class App: settings, engine, push, engine_now = {}, None, lambda *a: None, lambda *a: {}
STOP, LOCK, DONE, CARD, PIECES = S.Once(), threading.RLock(), {}, None, []


def job(kind, i, lane):
    s = Session(lane, f"{kind}{i}")
    if kind in ("a1", "a2", "b"):
        card = CARD.text(Q[i][0]) if kind == "b" else ""
        r = s.agent.ask((card + "\n\n" if card else "") + Q[i][0] + END); return dict(notes=card, answer=r["answer"], how=r["how"], right=right(i, r["answer"]), written=r["written"], read=r["read"], steps=r["steps"])
    x = S.Shift(App); x.lane, x.stop = lane, STOP
    if kind == "note":
        said = x.read(CARD, PIECES[i])
        with LOCK: kept = CARD.take(PIECES[i], said or "") if said else (0, 0)
        return dict(file=PIECES[i][0], line=PIECES[i][1], letters=len(PIECES[i][2]), kept=kept, said=said)
    if DONE["a1", i]["how"] != "done" or DONE["a2", i]["how"] != "done": return dict(state="no pair")
    one, two = ("a1", "a2") if kind == "look" else ("a2", "a1"); s.agent.task = Q[i][0] + END; return x.against(s, DONE[one, i]["answer"], DONE[two, i]["answer"]) or dict(state="nothing")


def load():
    f = OUT / "answers.jsonl"; [DONE.update({(d["kind"], d["i"]): d}) for l in (f.read_text("utf-8").splitlines() if f.exists() else []) for d in [json.loads(l)] if d.get("state") != "error" and d.get("how") != "error"]; return f


def main():
    global CARD
    b = L.busy(); assert not b, f"something is running: {b}"; assert L.battery() > 45, "battery"
    WORK.mkdir(parents=True, exist_ok=True); [shutil.copy2(H / f"{n}.py", WORK) for n in FILES if not (WORK / f"{n}.py").exists()]; f = load(); CARD = S.Card(OUT / "home", WORK); PIECES.extend(S.Card(OUT / "nothing", WORK).unread()); CARD.forget()
    for (k, j), d in sorted(DONE.items()):
        if k == "note": d["kept"] = CARD.take(PIECES[j], d["said"] or "")
    e = E.Engine(); print(f"started in {e.up():.0f} s, lanes {E.LANES}, conversation {E.CTX}", flush=True); App.engine = e; t0 = time.time(); todo = queue.PriorityQueue()
    order = [("note", j) for j in range(len(PIECES))] + [(k, i) for i in range(len(Q)) for k in ("a1", "a2", "look", "b", *(["swap"] if sys.argv[-1] == "swap" else []))]
    [todo.put((n, k, i)) for n, (k, i) in enumerate(order) if (k, i) not in DONE]

    def ready(k, i): return all(("note", j) in DONE for j in range(len(PIECES))) if k == "b" else ("a1", i) in DONE and ("a2", i) in DONE if k in ("look", "swap") else True

    def lane(n):
        while time.time() - t0 < MIN * 60 and not STOP.is_set():
            back, got = [], None
            with LOCK:
                while not todo.empty():
                    x = todo.get()
                    if ready(*x[1:]): got = x; break
                    back.append(x)
                [todo.put(x) for x in back]
            if not got:
                if not back: return
                time.sleep(1); continue
            t = time.time()
            try: d = job(got[1], got[2], n)
            except Exception as ex: d = dict(state="error", how="error", right=False, written=0, read=0, error=f"{type(ex).__name__}: {ex}"[:300])
            if STOP.is_set(): return
            d |= dict(kind=got[1], i=got[2], seconds=round(time.time() - t))
            with LOCK:
                DONE[got[1:]] = d
                with open(f, "a", encoding="utf-8") as g: g.write(json.dumps(d, ensure_ascii=False) + "\n")
                print(f"[{(time.time() - t0) / 60:5.1f}] {got[1]:4} {got[2]:2} {d['seconds']:4} s ", {k: d[k] for k in ("right", "state", "how", "written", "read", "steps", "error", "file", "kept") if k in d}, value(d.get("answer", ""))[:60], "|", Q[got[2]][1] if got[1] != "note" else "", flush=True)

    def guard():      # games, battery, memory
        low, n = 0, 0
        while not STOP.wait(15):
            free = E.memory_free() or 9; low = low + 1 if free < 1 else 0; n += 1
            if n % 20 == 1: print(f"[{(time.time() - t0) / 60:5.1f}] normal memory free {free:.1f} GB, graphics used {E.graphics_used():.1f}", flush=True)
            if {"cod.exe", "sp26-cod.exe"} & set(L.busy()) or L.battery() <= 45 or low > 2: print("stopped: game, battery or memory", flush=True); STOP.set()
    threading.Thread(target=guard, daemon=True).start(); T = [threading.Thread(target=lane, args=(n,)) for n in range(min(4, E.LANES))]
    try: [t.start() for t in T]; [t.join() for t in T]
    finally: STOP.set(); print("engine stopped:", e.down(), flush=True)
    report(); left = [x for _, *x in [(0, *k) for k in order] if tuple(x) not in DONE]
    if left: print(len(left), "jobs left"); sys.exit(3)      # night.py starts it again when the laptop is free


def report():
    A = [i for i in range(len(Q)) if all((k, i) in DONE for k in ("a1", "a2", "b"))]; D = DONE; sec = lambda d: d["written"] / 14.2 + d["read"] / 100; mean = lambda x: sum(x) / len(x)
    if A:
        both = lambda what: mean([(what(D["a1", i]) + what(D["a2", i])) / 2 for i in A]); one = lambda what: mean([what(D["b", i]) for i in A]); show = lambda f: f"{len(A) * f(lambda d: d['right']):.1f} right, {f(sec):.0f} s, {f(lambda d: d['read']):.0f} words read, {f(lambda d: d['written']):.0f} written"
        print(f"{len(A)} questions\n  without notes {show(both)}\n  with notes    {show(one)}\nNOTES", "HELP" if one(sec) <= .75 * both(sec) and len(A) * one(lambda d: d["right"]) >= len(A) * both(lambda d: d["right"]) - 1 else "DO NOT HELP ENOUGH")
    for look, one, two in (("look", "a1", "a2"), ("swap", "a2", "a1")):
        K = [i for i in range(len(Q)) if (look, i) in D]
        if not K: continue
        repaired = spoiled = 0; can = sum(not D[one, i]["right"] and D[two, i]["right"] for i in K)
        for i in K:
            d = D[look, i]; P = [p for p in d.get("points", []) if p["verdict"] in ("other", "neither")]; r1, r2 = D[one, i]["right"], D[two, i]["right"]
            repaired += not r1 and r2 and any(p["verdict"] == "other" for p in P); spoiled += r1 and bool(P); print("  ", i, one, r1, two, r2, d.get("state"), [(p["what"][:50], p["verdict"], p["why"][:90]) for p in d.get("points", [])])
        silent = sum(not D[one, i]["right"] and D[look, i].get("state") in ("same", "kept", "nothing", "none") for i in K)
        print(f"{look}: {len(K)} pairs | first answer wrong {sum(not D[one, i]['right'] for i in K)}, the second had it {can}, repaired {repaired}, right one spoiled {spoiled}, wrong and nobody noticed {silent}\nSECOND LOOK", "NO VERDICT" if not can else "HELPS" if repaired >= can / 2 and spoiled <= 1 else "DOES NOT HELP")


if __name__ == "__main__":
    if sys.argv[-1] == "report": load(); report()
    elif sys.argv[-1] == "truth": [print(i, a) for i, (_, a) in enumerate(Q)]
    else: main()
