"""THE MACHINE AT THE RIGHT TIME (30 December 2026). Look only: Muse thinks and writes programs, nothing is run on this laptop. The programs run later on Kaggle's free processor (run_programs.py).
Reason [M], practice of 30 December, 116 thoughts of at most 3,000 words on 29 problems: 44 of 47 failures ran out of room, only 3 finished with a wrong answer. 26 of the 47 stand on nine problems that a ten-line program settles in under a second (all nine programs were written and run).
Two ways, both with the app's own prompt and tools (the prompt already says "for counting and checks, write a short script"):
offer   the app as it is, up to CAP words of thought, then its sentence "I have thought long enough"
early   a thought that has not ended after FIRST words is ended with a sentence that reaches for the machine. Nothing is lost: Muse's format keeps the thought in front of the call
Known relatives: START (arXiv 2503.04625) and CoRT (2510.20342) train a model to do this; START without training: 50.0 -> 56.7 (AIME 24), 80 -> 90 (AMC 23), 41.4 -> 42.0 (code).
MARKS, written on 30 December 22:15 before the first run. Unit: the problem; "alone" = Muse's four thoughts of the practice (last call included); a run is right if its FIRST program prints the right answer, or if it answers rightly without one:
RIGHT TIME   early at least 8 points above alone, and the 95% interval (4,000 draws) leaves out 0
CHEAPER      early needs at most half the words of alone
HARMLESS     on the problems that were always solved alone early loses at most 7 points
If offer comes within 3 points of early with at most 1.3 times its words, the app already does it and nothing changes.
Weak side: the idea came from these same 30 problems, so a pass has to be repeated on fresh ones.
python machine.py OUT.jsonl MINUTES [TAKES]      goes on where OUT.jsonl ends"""
import json, os, re, subprocess, sys, threading, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; R = HERE.parents[3]; sys.path[:0] = [str(HERE.parents[1] / "mind"), str(HERE.parents[1] / "hearing")]
CAP, FIRST, PROGRAM, LANES, LEVEL = 3000, 600, 2000, 8, dict(reasoning_effort="xhigh", current_date="")
SAY = dict(offer=" I have thought long enough; now the next step.", early=" That is a lot to work out by hand. A small program is faster and surer, so I write it now and run it."); ROOM = dict(offer=CAP, early=FIRST)
CODE = re.compile(r"python|node|awk|perl|\bbc\b|<<|\bfor\b")


def app():
    """The prompt, the tools and the line about the folder of the installed app, from its own files."""
    code = "import sys, json, tempfile; sys.path.insert(0, sys.argv[1]); import agent, tools; print(json.dumps([agent.PROMPT, tools.SPECS, agent.surroundings(tempfile.mkdtemp())]))"
    return json.loads(subprocess.run([sys.executable, "-X", "utf8", "-c", code, str(R / "muse-harness-next")], capture_output=True, text=True, encoding="utf-8", check=True).stdout.splitlines()[-1])


def program(calls):
    """The first call that brings a program: [tool, text]. None if there is none."""
    for name, raw in calls:
        try: a = json.loads(raw)
        except ValueError: continue
        t = str(a.get("command") if name == "bash" else a.get("content") if name == "write" else "") if isinstance(a, dict) else ""
        if len(t) > 40 and (name == "write" or CODE.search(t)): return [name, t]
    return None


def number(text): m = re.findall(r"\\boxed\{([^}]*)\}", text or "") or re.findall(r"\*\*([\d,\s]+)\*\*", text or ""); return re.sub(r"\D", "", m[-1]) if m else ""


def main(out, minutes, takes=1):
    end = time.time() + 60 * float(minutes); os.environ.setdefault("MUSE_CTX", "65536"); import mind; mind.LANES = LANES // 2; prompt, specs, place = app(); P = {p["id"]: p for l in open(HERE / "problems/chosen.jsonl", encoding="utf-8") for p in [json.loads(l)]}
    ids = list(dict.fromkeys(json.loads(l)["id"] for l in list(open(Path(out).parent / "tries.jsonl", encoding="utf-8"))[1:])); rows = [json.loads(l) for l in open(out, encoding="utf-8")] if Path(out).exists() else []; done = {(r["id"], r["arm"], r["take"]) for r in rows}
    jobs = [j for k in range(int(takes)) for arm in SAY for i in ids for j in [(i, arm, k)] if j not in done]; print(f"{len(ids)} problems, {len(jobs)} runs to do", flush=True); K, E, e = mind.engine(); system, lock, bad = dict(role="system", content=prompt), threading.Lock(), []

    def lane(i):
        try:
            me = E.Engine(lane=i); time.sleep(i)
            while time.time() < end - 200:
                with lock:
                    if not jobs: return
                    name, arm, k = jobs.pop(0)
                me.slot("erase"); assert me.slot("restore", key), "the start prompt does not come back"; p, t = P[name], time.time(); q = [system, dict(role="user", content=f"{place}\n\n{p['text']}\n\nGive the final answer as a whole number in \\boxed{{}}.")]
                d = K.post("/v1/chat/completions", dict(messages=q, tools=specs, tool_choice="auto", parallel_tool_calls=True, max_tokens=ROOM[arm] + PROGRAM, id_slot=i, cache_prompt=True, reasoning_format="auto", reasoning_budget_tokens=ROOM[arm], reasoning_budget_message=SAY[arm], chat_template_kwargs=LEVEL, seed=7000 * (k + 1) + int(name.split("/")[1])))
                c = d["choices"][0]; m, v = c["message"], d.get("timings", {}); thought = m.get("reasoning_content") or ""; calls = [[x["function"]["name"], x["function"]["arguments"]] for x in m.get("tool_calls") or []]; code = program(calls); said = number(m.get("content")) if not calls else ""
                row = dict(id=name, arm=arm, take=k, answer=p["answer"], words=v.get("predicted_n"), read=v.get("prompt_n"), forced=SAY[arm].strip() in thought, end=c["finish_reason"], thought=thought, text=m.get("content") or "", calls=calls, program=code, said=said, seconds=round(time.time() - t))
                with lock:
                    rows.append(row); open(out, "a", encoding="utf-8").write(json.dumps(row) + "\n"); print(f"{len(rows):3} {name:10} {arm:5} {row['words']:5} words {'stopped' if row['forced'] else 'by itself':9} {'program ' + code[0] + ' ' + str(len(code[1])) if code else 'other call ' + calls[0][0] if calls else 'says ' + (said or '-') + (' right' if said == p['answer'] else ' wrong')} | {row['seconds']} s, read {row['read']}", flush=True)
                    first = [r for r in rows if r["arm"] == "early"][:8]; assert len(first) < 8 or any(r["program"] for r in first), "no program in eight runs: this way of asking does not work"
        except Exception as x: bad.append(x); print(f"lane {i} stopped: {type(x).__name__} {str(x)[:300]}", flush=True)
    try:
        lead = K.post("/apply-template", dict(messages=[system, dict(role="user", content="x")], tools=specs, chat_template_kwargs=LEVEL))["prompt"]; lead = lead[:lead.rindex("<|start|>user")]; key = e.start_key([system], specs, "machine"); t = time.time()
        if not e.slot("restore", key): K.post("/completion", dict(prompt=lead, id_slot=0, n_predict=0, cache_prompt=True)); assert e.slot("save", key), "the start prompt cannot be kept"
        print(f"start prompt ready after {time.time() - t:.0f} s", flush=True); X = [threading.Thread(target=lane, args=(i,)) for i in range(LANES)]; [x.start() for x in X]; [x.join() for x in X]; print(f"MACHINE DONE: {len(rows)} runs, {sum(r['words'] or 0 for r in rows)} words", flush=True)
    finally: print("stopped", e.down(), flush=True)
    assert len(bad) < LANES, "no lane is left"


if __name__ == "__main__": main(*sys.argv[1:])
