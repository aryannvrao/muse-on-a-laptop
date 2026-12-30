"""Muse practises on older contest problems near its own height (open-r1/codeforces, TRAIN part, CC-BY 4.0). Never the exam: no contest and no title of the test part.
python practise.py tasks FOLDER LOW HIGH HOW_MANY      fetches problems and tests, writes FOLDER/tasks.json
python practise.py run FOLDER PORT AT_ONCE MINUTES BOOK [TRIES]      every problem TRIES times, one problem after the other, until the time is up; the whole thinking is kept. TRIES 2+2: two tries, and two more only where one was right and one was not
Only on Kaggle and Colab. A task is good practice if some tries succeed and some fail."""
import collections, concurrent.futures as cf, json, os, sys, tempfile, threading, time, urllib.request
from pathlib import Path
import ladder, native, tasks
from answers import code_block
SHARDS, NEED = 11, ("id", "contest_id", "index", "title", "rating", "time_limit", "memory_limit", "description", "input_format", "output_format", "note", "examples", "official_tests", "executable", "input_mode", "interaction_format", "generated_checker", "generated_tests")


def choose(rows, exam, low, high, many):
    """Problems of this height, by lot. Whatever shares a contest or a title with the exam's collection stays out."""
    C, T = {str(r["contest_id"]) for r in exam}, {(r["title"] or "").strip().lower() for r in exam}; seen, out = set(), []
    for r in sorted((r for r in rows if r["rating"] and low <= r["rating"] <= high and tasks.fits(r)), key=lambda r: tasks.lot("practice " + r["id"])):
        name = (r["title"] or "").strip().lower()
        if str(r["contest_id"]) in C or name in T or name in seen: continue
        seen.add(name); out.append(r)
        if len(out) == many: break
    return out


def prepare(folder, low, high, many):
    import pyarrow.parquet as pq
    folder, t0 = Path(folder), time.time(); (folder / "tests").mkdir(parents=True, exist_ok=True); tmp = Path(tempfile.mkdtemp()); exam = pq.read_table(tasks.get("data/test-00000-of-00001.parquet", tmp / "exam.parquet"), columns=["id", "contest_id", "title"]).to_pylist()

    def shard(i):
        f = Path(tasks.get(f"data/train-{i:05d}-of-{SHARDS:05d}.parquet", tmp / f"{i}.parquet")); out = []
        for b in pq.ParquetFile(f).iter_batches(batch_size=64, columns=list(NEED)): out += [r for r in b.to_pylist() if r["rating"] and low <= r["rating"] <= high and tasks.fits(r)]
        f.unlink(); return out
    with cf.ThreadPoolExecutor(4) as pool: rows = [r for part in pool.map(shard, range(SHARDS)) for r in part]
    P = choose(rows, exam, low, high, many); print(len(rows), f"older problems from {low} to {high},", len(P), "taken", flush=True); by = collections.defaultdict(list); [by[r["contest_id"]].append(r) for r in P]; have = {}

    def one(c):
        try: f = Path(tasks.get(f"generated_tests/test_cases_{int(c):04d}.parquet", tmp / f"t{c}.parquet"))
        except RuntimeError: return {}
        T = tasks.choose(f, {r["id"] for r in by[c]}); f.unlink()
        for r in by[c]: (folder / "tests" / (r["id"].replace("/", "-") + ".json")).write_text(json.dumps([dict(input=x["input"], output=x["output"]) for x in r["official_tests"] or [] if not x["input"].rstrip().endswith("...") and not x["output"].rstrip().endswith("...")] + T.get(r["id"], [])), "utf-8")
        return {r["id"]: len(T.get(r["id"], [])) for r in by[c]}
    with cf.ThreadPoolExecutor(6) as pool:
        for d in pool.map(one, by): have |= d
    keep = ("id", "contest_id", "index", "title", "rating", "time_limit", "memory_limit", "description", "input_format", "output_format", "note", "examples"); P = [{k: r[k] for k in keep} for r in P if have.get(r["id"], 0) >= 5]
    part = folder / "tasks.part"; part.write_text(json.dumps(P), "utf-8"); part.rename(folder / "tasks.json"); print(f"PRACTICE READY: {len(P)} problems, {(time.time() - t0) / 60:.1f} minutes", flush=True); return P


def ask(port, t, seconds, who=None):      # who practises: MUSE_WHO = {"model", "level", "line"}, else Muse as downloaded
    who = dict(model="muse", level=ladder.EFFORT, line="") | (who or json.loads(os.environ.get("MUSE_WHO") or "{}")); b = dict(model=who["model"], messages=ladder.messages(ladder.question(t), who["line"]), max_tokens=ladder.MOST, chat_template_kwargs=dict(reasoning_effort=who["level"])); t0 = time.time()
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=max(30, seconds)))
    c = r["choices"][0]; m = c["message"]; return dict(text=m.get("content") or "", thinking=m.get("reasoning") or m.get("reasoning_content") or "", end=c["finish_reason"], tokens=r["usage"]["completion_tokens"], seconds=round(time.time() - t0, 1))


def summary(rows):
    by = collections.defaultdict(list); [by[r["id"]].append(r["cls"] == "solved") for r in rows if r["cls"] != "late"]; full = [v for v in by.values() if len(v) > 1]; edge = sum(0 < sum(v) < len(v) for v in full); n = collections.Counter(r["cls"] for r in rows)
    print(f"PRACTICE: {len(rows)} answers to {len(by)} problems | {dict(n)} | solved every time {sum(all(v) for v in full)}, sometimes {edge}, never {sum(not any(v) for v in full)} | words {sum(r['tokens'] for r in rows)}", flush=True); return n, edge


def run(folder, port, at_once, minutes, book, tries=4, more=0, talk=ask, judge=native.judge, prove=native.prove):
    folder, end, lock, rows, speeds = Path(folder), time.time() + minutes * 60, threading.Lock(), [], []; prove()
    while not (folder / "tasks.json").exists() and time.time() < end - 300: time.sleep(5)
    P = json.loads((folder / "tasks.json").read_text("utf-8")); left = [(t, k) for t in P for k in range(tries)]; check = cf.ThreadPoolExecutor(max(2, os.cpu_count() // 2)); judged = []; first, busy = collections.defaultdict(list), [0]; print(len(P), f"problems, {tries} tries each" + f" and {more} more where they differ" * bool(more) + f", {at_once} at once, {(end - time.time()) / 60:.0f} minutes", flush=True)

    def last_start(): return end - (1.15 * ladder.MOST / sorted(speeds)[len(speeds) // 4] if len(speeds) > 7 else 360)

    def mark(t, k, r):
        if r["end"] != "stop": c, why = "open", "cut off"
        else:
            try: c, why, _ = judge(t, json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8")), code_block(r["text"]))
            except Exception as e: c, why = "late", f"judge: {type(e).__name__} {str(e)[:80]}"
        with lock:
            busy[0] -= 1; first[t["id"]].append(c)
            if more and len(first[t["id"]]) == tries and len({x == "solved" for x in first[t["id"]] if x != "late"}) == 2: left[:0] = [(t, tries + j) for j in range(more)]
            rows.append(dict(id=t["id"], cls=c, tokens=r["tokens"])); open(book, "a", encoding="utf-8").write(json.dumps(dict(id=t["id"], rating=t["rating"], take=k, cls=c, why=why, question=ladder.question(t) if k == 0 else "") | r) + "\n")
            if len(rows) % 10 == 0: n = collections.Counter(x["cls"] for x in rows); print(len(rows), "answers", dict(n), f"{(end - time.time()) / 60:.0f} minutes left", flush=True)

    def lane():
        while True:
            with lock:
                if time.time() > last_start() or not left and not busy[0]: return
                if left: t, k = left.pop(0); busy[0] += 1
                else: t = None
            if t is None: time.sleep(1); continue      # a judged try may still ask for more
            try: r = talk(port, t, end - time.time())
            except Exception as e: print("no answer:", t["id"], type(e).__name__, str(e)[:100], flush=True); busy[0] -= 1; continue
            if r["seconds"]: speeds.append(r["tokens"] / r["seconds"])
            judged.append(check.submit(mark, t, k, r))
    L = [threading.Thread(target=lane) for _ in range(at_once)]; [x.start() for x in L]; [x.join() for x in L]; check.shutdown(wait=True); return summary(rows)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "tasks": prepare(a[1], int(a[2]), int(a[3]), int(a[4]))
    else: run(a[1], int(a[2]), int(a[3]), float(a[4]), a[5], *map(int, (a[6] if len(a) > 6 else "4").split("+"))); print("PRACTICE DONE")
