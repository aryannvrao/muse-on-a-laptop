"""The ladder: contest problems with an official difficulty number, 1600 to 3500 (open-r1/codeforces, CC-BY 4.0, test part, contests of August 2024 to February 2025). Only an exam, never training material.
python tasks.py FOLDER [SURE.json]   writes FOLDER/tasks.json and FOLDER/tests/ID.json. Only for Kaggle and Colab (about 10 GB pass through)."""
import collections, concurrent.futures as cf, hashlib, heapq, json, re, sys, tempfile, time, urllib.request
from pathlib import Path
BASE = "https://huggingface.co/datasets/open-r1/codeforces/resolve/fbe3f6e903ee854eec2e69e9d96d0306cde59baf/"
LOW, BIG, OTHER, MOST = 1600, 3, 7, 6_000_000      # lowest difficulty; the biggest generated tests and others by lot; no test longer than MOST
ANY = re.compile(r"any of them|multiple (possible |valid |correct |optimal |suitable )*(answers|solutions|ways|options)|several (possible |valid |correct |suitable )*(answers|solutions|ways|options)|(print|output|find|return|choose) any|any (valid|suitable|correct|one|possible|order)|in arbitrary order", re.I)
lot = lambda text: hashlib.sha256(text.encode()).hexdigest()


def get(name, to):
    for k in range(5):
        try: urllib.request.urlretrieve(BASE + name, to); return to
        except OSError as e: print("again:", name, type(e).__name__, flush=True); time.sleep(5 * (k + 1))
    raise RuntimeError("not available: " + name)


def fits(r):
    """One right answer per input (no special checker), plain input and output, big generated tests available."""
    return bool(r["rating"]) and r["rating"] >= LOW and r["executable"] and r["input_mode"] == "stdio" and not r["interaction_format"] and not r["generated_checker"] and (r["generated_tests"] or 0) >= 8 and not ANY.search(" ".join(r[k] or "" for k in ("description", "output_format", "note")))


def pick(rows, sure=None):
    """Every problem once (two divisions often share one), in the order of the exam: one of each step of 200, then again."""
    seen, steps = set(), collections.defaultdict(list)
    for r in sorted((r for r in rows if fits(r)), key=lambda r: lot(r["id"])):
        if r["title"] in seen or (sure is not None and r["id"] not in sure): continue
        seen.add(r["title"]); steps[step(r["rating"])].append(r)
    return [v[i] for i in range(max(map(len, steps.values()), default=0)) for _, v in sorted(steps.items()) if i < len(v)]


def step(rating): return min(3200, int(rating) // 200 * 200)


def choose(path, wanted):
    """The biggest tests and some others of every wanted problem, without holding the whole file in memory."""
    import pyarrow.parquet as pq
    big, rest, n = collections.defaultdict(list), collections.defaultdict(list), 0
    for b in pq.ParquetFile(path).iter_batches(batch_size=16, columns=["problem_id", "input", "output"]):
        for i, x, y in zip(*(b.column(c).to_pylist() for c in ("problem_id", "input", "output"))):
            n += 1      # its place in the file, the same in every run
            if i not in wanted or not x or not y or len(x) > MOST or len(y) > MOST: continue
            t = dict(input=x, output=y); heapq.heappush(big[i], (len(x), n, t)); low = heapq.heappop(big[i]) if len(big[i]) > BIG else None
            if low: heapq.heappush(rest[i], (-int(lot(f"{i} {low[1]}")[:12], 16), low[1], low[2])); len(rest[i]) > OTHER and heapq.heappop(rest[i])
    return {i: [t for *_, t in sorted(rest[i], key=lambda x: x[1])] + [t for *_, t in sorted(big[i], key=lambda x: x[:2])] for i in big}


def prepare(folder, sure=None, only=None):
    import pyarrow.parquet as pq
    folder, t0 = Path(folder), time.time(); (folder / "tests").mkdir(parents=True, exist_ok=True); tmp = Path(tempfile.mkdtemp())
    rows = pq.read_table(get("data/test-00000-of-00001.parquet", tmp / "all.parquet")).to_pylist(); P = [r for r in pick(rows, sure) if not only or r["contest_id"] in only]
    print(len(rows), "problems,", len(P), "for the ladder:", dict(sorted(collections.Counter(step(r["rating"]) for r in P).items())), flush=True); by = collections.defaultdict(list); [by[r["contest_id"]].append(r) for r in P]

    def one(c):
        f = get(f"generated_tests/test_cases_{int(c):04d}.parquet", tmp / f"{c}.parquet"); T = choose(f, {r["id"] for r in by[c]}); f.unlink()
        for r in by[c]: (folder / "tests" / (r["id"].replace("/", "-") + ".json")).write_text(json.dumps([dict(input=x["input"], output=x["output"]) for x in r["official_tests"] or [] if not x["input"].rstrip().endswith("...") and not x["output"].rstrip().endswith("...")] + T.get(r["id"], [])), "utf-8")
        return {r["id"]: len(T.get(r["id"], [])) for r in by[c]}
    have = {}
    with cf.ThreadPoolExecutor(3) as pool:
        for d in pool.map(one, by): have |= d
    P = [{k: r[k] for k in ("id", "contest_id", "index", "title", "rating", "time_limit", "memory_limit", "description", "input_format", "output_format", "note", "examples")} for r in P if have[r["id"]] >= 5]
    part = folder / "tasks.part"; part.write_text(json.dumps(P), "utf-8"); part.rename(folder / "tasks.json")      # appears only when everything is there
    print(f"LADDER READY: {len(P)} problems, {sum(f.stat().st_size for f in (folder / 'tests').iterdir()) // 10**6} MB of tests, {(time.time() - t0) / 60:.1f} minutes", flush=True); return P


if __name__ == "__main__": prepare(sys.argv[1], set(json.loads(Path(sys.argv[2]).read_text())) if len(sys.argv) > 2 else None)
