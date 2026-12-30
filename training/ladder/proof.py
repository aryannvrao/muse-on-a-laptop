"""Is the ladder fair? python proof.py FOLDER   Programs of people (open-r1/codeforces-submissions, CC-BY 4.0) are judged: accepted ones must pass, refused ones must be caught. Only for Kaggle, no graphics card.
Rule, fixed on 28 December before the first run: a problem is SURE if at least one accepted program passes and at least half of the accepted ones do. Marks: at least 60 sure problems; at least 80% of the refused programs caught on them."""
import collections, concurrent.futures as cf, json, os, sys, time, urllib.request
from pathlib import Path
import native, tasks
BASE = "https://huggingface.co/datasets/open-r1/codeforces-submissions/resolve/main/"


def main(folder, right=3, wrong=4):
    import pyarrow.parquet as pq
    folder = Path(folder); native.prove(); P = {t["id"]: t for t in json.loads((folder / "tasks.json").read_text("utf-8"))}; names = {(t["contest_id"], t["index"]): t["id"] for t in P.values()}; work = []
    for kind, most in (("selected_accepted", right), ("selected_incorrect", wrong)):
        name = next(x["path"] for x in json.load(urllib.request.urlopen("https://huggingface.co/api/datasets/open-r1/codeforces-submissions/tree/main/" + kind)) if x["path"].endswith(".parquet")); f = folder / (kind + ".parquet"); urllib.request.urlretrieve(BASE + name, f); by = collections.defaultdict(list)
        for r in pq.read_table(f, columns=["submission_id", "source", "contestId", "problem_index", "programmingLanguage", "verdict"]).to_pylist():
            i = names.get((str(r["contestId"]), r["problem_index"]))
            if i and r["source"] and "C++" in r["programmingLanguage"]: by[i].append(r)
        for i, v in by.items(): work += [(i, kind == "selected_accepted", r["verdict"], r["source"]) for r in sorted(v, key=lambda r: tasks.lot(str(r["submission_id"])))[:most]]
        print(kind, sum(map(len, by.values())), "C++ programs for", len(by), "of", len(P), "problems", flush=True)
    t0 = time.time()

    def one(w): return w[0], w[1], w[2], *native.judge(P[w[0]], json.loads((folder / "tests" / (w[0].replace("/", "-") + ".json")).read_text("utf-8")), w[3])
    with cf.ThreadPoolExecutor(max(2, os.cpu_count() - 1)) as pool: R = list(pool.map(one, work))
    G, B = collections.defaultdict(list), collections.defaultdict(list); [(G if r[1] else B)[r[0]].append(r[3]) for r in R]; print(f"{len(R)} programs judged in {(time.time() - t0) / 60:.1f} minutes")
    sure = sorted(i for i, v in G.items() if v.count("solved") and 2 * v.count("solved") >= len(v)); no = {i: dict(collections.Counter(v)) for i, v in G.items() if i not in sure}
    print("accepted programs:", dict(collections.Counter(c for v in G.values() for c in v)), "| refused programs:", dict(collections.Counter(c for v in B.values() for c in v)))
    caught = [c != "solved" for i in sure for c in B.get(i, [])]; share = sum(caught) / max(1, len(caught)); print("not sure:", no); print("reasons at refused programs that pass:", dict(collections.Counter(r[2] for r in R if not r[1] and r[3] == "solved")))
    print("SURE", len(sure), "problems by step:", dict(sorted(collections.Counter(tasks.step(P[i]["rating"]) for i in sure).items())), f"| refused programs caught: {sum(caught)} of {len(caught)} = {share:.0%}"); print("SURE LIST", json.dumps(sure)); (folder / "sure.json").write_text(json.dumps(sure))
    print("PROOF PASSED" if len(sure) >= 60 and share >= .8 else "PROOF MISSED", flush=True)


if __name__ == "__main__": main(sys.argv[1])
