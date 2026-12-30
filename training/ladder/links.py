"""Which link breaks? (28 December 2026, loop round 4). To solve a problem Muse has to FIND the key idea, TRUST it and BUILD the program. The same problem is given three times under the app's rule (a thought ends at CAP words, then the answer):
   alone      the problem as it is
   maybe      + the official explanation, called "a note from another contestant, it may be right or wrong"
   official   + the same words, called the official explanation
The words are the same in maybe and official, only the label differs, so what lies between them is doubt and nothing else. All failures split without a rest: 100 - alone = FINDING (maybe - alone) + TRUSTING (official - maybe) + BUILDING (100 - official).
MARK, fixed on 28 December before any run: a link is THE LEAK if it is the largest of the three in at least 80% of 4,000 draws over the problems and costs at least 10 points. Then the next lessons are made for that link. Else: no clear leak, nothing is decided.
A problem counts only if all three runs came to their own end. The explanation is in the question, never in a lesson.
python links.py run FOLDER PORT MINUTES OUT.jsonl [TRIES.jsonl [AT_ONCE]]      needs FOLDER/key.json (key.py fetch). The last line says the leak: LEAK finding|trusting|building|none"""
import collections, concurrent.futures as cf, json, os, random, sys, threading, time
from pathlib import Path
import ladder, limit, native
from answers import code_block
CAP, REST, LAST = 12000, 5000, 20 * 60
LABEL = dict(alone=None, maybe="Here is a note from another contestant. It may be right or wrong:\n", official="Here is the official explanation of this task, written by its authors. It is right:\n")
LINKS = dict(finding=("maybe", "alone"), trusting=("official", "maybe"), building=(None, "official"))


def told(t, arm, e): return t if LABEL[arm] is None else t | dict(note=((t.get("note") or "").strip() + "\n\n" + LABEL[arm] + e).strip())


def order(tasks, keys, tries, seed=1):
    """Problems with an explanation: first those Muse has failed at least once, then the untried ones. Those it always solves have nothing to lose and stay out."""
    by = collections.defaultdict(list); [by[r["id"]].append(r["cls"] == "solved") for r in tries if r["cls"] != "late"]; P = [t for t in tasks if t["id"] in keys and not (len(by[t["id"]]) > 1 and all(by[t["id"]]))]; random.Random(seed).shuffle(P); return sorted(P, key=lambda t: not by[t["id"]])


def losses(V):
    m = {a: 100 * sum(v[a] for v in V) / len(V) for a in LABEL} | {None: 100.}; return {k: m[a] - m[b] for k, (a, b) in LINKS.items()}


def report(rows):
    by = collections.defaultdict(lambda: collections.defaultdict(list)); [by[r["id"], r["take"]][r["arm"]].append(r) for r in rows]; one = collections.defaultdict(list); [one[i].append({a: float(g[a][0]["cls"] == "solved") for a in LABEL}) for (i, _), g in by.items() if len(g) == len(LABEL)]
    V = [{a: sum(x[a] for x in v) / len(v) for a in LABEL} for v in one.values()]
    if len(V) < 15: print("LINKS: too few whole problems:", len(V), "\nLEAK none", flush=True); return "none"
    for a in LABEL: R = [g[a][0] for g in by.values() if len(g) == len(LABEL)]; print(f"{a:9} solved {100 * sum(v[a] for v in V) / len(V):5.1f}% | words {sum(r['tokens'] for r in R) / len(R):6.0f} | thought ended for it {sum(r['forced'] for r in R) / len(R):.0%} | wrong program {sum(r['cls'] == 'wrong' for r in R) / len(R):.0%}")
    L = losses(V); D = [losses([V[i] for i in d]) for d in ladder.draws(len(V), 4000)]; top = {k: sum(max(x, key=x.get) == k for x in D) / len(D) for k in LINKS}; print(f"{len(V)} problems. Of {sum(L.values()):.0f} points lost:")
    for k in LINKS: s = sorted(x[k] for x in D); print(f"   {k:9} {L[k]:+5.1f} (95% {s[100]:+.1f} to {s[3899]:+.1f}), the largest in {top[k]:.0%} of the draws")
    k = max(L, key=L.get); leak = k if top[k] >= .8 and L[k] >= 10 else "none"; print("LEAK", leak, flush=True); return leak


def run(folder, port, minutes, out, tries=(), at_once=64, judge=native.judge, prove=native.prove, talk=limit.capped, last=None):
    prove(); folder, end, lock, rows = Path(folder), time.time() + float(minutes) * 60, threading.Lock(), []; left = lambda: end - time.time(); last = LAST if last is None else last; who = dict(model="muse", level=ladder.EFFORT, line="") | json.loads(os.environ.get("MUSE_WHO") or "{}")
    K = json.loads((folder / "key.json").read_text("utf-8")); P = order(json.loads((folder / "tasks.json").read_text("utf-8")), K, tries); arm = dict(model=who["model"], line=who["line"], cap=CAP, rest=REST, chat_template_kwargs=dict(reasoning_effort=who["level"])); check = cf.ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)); print(f"{len(P)} problems with an explanation, {left() / 60:.0f} minutes", flush=True)

    def mark(t, k, a, r):
        c = "open"
        if r["end"] == "stop":
            try: c = judge(t, json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8")), code_block(r["text"]))[0]
            except Exception as e: print("judge:", type(e).__name__, str(e)[:80], flush=True); return
        with lock: rows.append(dict(id=t["id"], rating=t.get("rating"), take=k, arm=a, cls=c) | {x: r[x] for x in ("tokens", "forced", "end")}); open(out, "a", encoding="utf-8").write(json.dumps(rows[-1] | dict(text=r["text"], thinking=r["thinking"])) + "\n")

    def one(x):
        k, t, a = x
        if left() < last: return
        try: check.submit(mark, t, k, a, talk(port, arm, told(t, a, K[t["id"]]), left()))
        except Exception as e: print("lost:", t["id"], a, type(e).__name__, str(e)[:80], flush=True)
    limit.TURN or limit.setup(port)
    with cf.ThreadPoolExecutor(int(at_once)) as pool: list(pool.map(one, [(k, t, a) for k in range(2) for t in P for a in LABEL]))
    check.shutdown(wait=True); return report(rows)


if __name__ == "__main__":
    a = sys.argv[1:]; os.nice(10); T = [json.loads(l) for l in open(a[5], encoding="utf-8")] if len(a) > 5 and os.path.exists(a[5]) else []; Path(a[4]).with_suffix(".leak").write_text(run(a[1], int(a[2]), float(a[3]), a[4], T, *map(int, a[6:7])))
