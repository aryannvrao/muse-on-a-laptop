"""Does the ladder's judge catch wrong programs? python faults.py FOLDER ALL_FOLDER   No refused programs of people exist for contests this new, so:
1. one small fault by rule in an accepted program (three per problem). Some faults change nothing, so the measure is: of the faults that ALL tests of the collection catch, how many do our ten catch?
2. programs accepted for the easy version of a problem, judged by the tests of the hard version. A few of them may be good enough for both.
Marks, fixed on 28 December, 03:35, before the run: 1. at least 90%; at least 50% of all faults caught. 2. at least 70% caught."""
import collections, concurrent.futures as cf, json, os, random, re, sys, time, urllib.request
from pathlib import Path
import native, tasks
from proof import BASE
SWAP = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "==", "&&": "||", "||": "&&"}
PLACE = re.compile(r"(?<=[\w)\]])( ?)(<=|>=|==|!=|&&|\|\||<|>|[+-](?= ?1\b))( ?)(?=[\w(])")


def spoil(code, seed):
    """One comparison, one "and/or" or one +1/-1 is changed. Signs of templates and streams (vector<int>, cin >> x) are not touched: those stand without blanks or doubled."""
    good = []
    for m in PLACE.finditer(code):
        s, line = m[2], code[code.rfind("\n", 0, m.start()) + 1:m.start()]
        if line.lstrip().startswith("#") or "template" in line or (s in "<>" and not (m[1] and m[3])): continue
        good.append((m.start(2), m.end(2), SWAP.get(s) or {"+": "-", "-": "+"}[s]))
    if not good: return None
    a, b, new = random.Random(seed).choice(good); return code[:a] + new + code[b:]


def pairs(P):
    """easy version -> hard version: same contest and letter, numbers 1 and 2, and the same form of input"""
    by = {(t["contest_id"], t["index"]): t for t in P.values()}
    return {t["id"]: by[c, i[:-1] + "2"]["id"] for (c, i), t in by.items() if i.endswith("1") and (c, i[:-1] + "2") in by and by[c, i[:-1] + "2"]["input_format"] == t["input_format"]}


def main(folder, whole):
    import pyarrow.parquet as pq
    folder, whole, t0 = Path(folder), Path(whole), time.time(); native.prove(); P = {t["id"]: t for t in json.loads((folder / "tasks.json").read_text("utf-8"))}; names = {(t["contest_id"], t["index"]): t["id"] for t in P.values()}; by = collections.defaultdict(list)
    f = folder / "selected_accepted.parquet"; urllib.request.urlretrieve(BASE + next(x["path"] for x in json.load(urllib.request.urlopen("https://huggingface.co/api/datasets/open-r1/codeforces-submissions/tree/main/selected_accepted")) if x["path"].endswith(".parquet")), f)
    for r in pq.read_table(f, columns=["submission_id", "source", "contestId", "problem_index", "programmingLanguage"]).to_pylist():
        i = names.get((str(r["contestId"]), r["problem_index"])); i and r["source"] and "C++" in r["programmingLanguage"] and by[i].append(r)
    for v in by.values(): v.sort(key=lambda r: tasks.lot(str(r["submission_id"])))
    load = lambda where, i: json.loads((where / "tests" / (i.replace("/", "-") + ".json")).read_text("utf-8")); easy = pairs(P); work = [("easy", h, r["source"]) for e, h in easy.items() for r in by[e][:3]]
    work += [("fault", i, s) for i, v in by.items() for k in range(3) for s in [spoil(v[k % len(v)]["source"], f"{i} {k}")] if s]; print(len(easy), "pairs of easy and hard,", len(work), "programs", flush=True)

    def one(w):
        kind, i, code = w; c = native.judge(P[i], load(folder, i), code)[0]
        return kind, i, c, native.judge(P[i], load(whole, i), code)[0] if kind == "fault" and c == "solved" else c
    with cf.ThreadPoolExecutor(max(2, os.cpu_count() - 1)) as pool: R = list(pool.map(one, work))
    print(f"judged in {(time.time() - t0) / 60:.1f} minutes"); F = [r for r in R if r[0] == "fault" and r[2] != "open"]; E = [r for r in R if r[0] == "easy" and r[2] != "open"]; n = lambda R, k: dict(collections.Counter(r[k] for r in R))
    ours, everything = sum(r[2] != "solved" for r in F), sum(r[3] != "solved" for r in F); a, b, e = ours / max(1, everything), ours / max(1, len(F)), sum(r[2] != "solved" for r in E) / max(1, len(E))
    print("faults, our tests:", n(F, 2), "| all tests:", n(F, 3)); print("easy programs at the hard version:", n(E, 2)); print("faults that only all tests catch:", [r[1] for r in F if r[2] == "solved" != r[3]])
    print("programs that pass:", {i: c for i, c in collections.Counter(r[1] for r in F if r[3] == "solved").items() if c == 3}, "<- problems where three of three faults stay unseen")
    print(f"1. of the faults that all tests catch, ours catch {ours} of {everything} = {a:.0%} (mark 90%); of all faults {ours} of {len(F)} = {b:.0%} (mark 50%) | 2. easy programs caught {e:.0%} of {len(E)} (mark 70%)"); print("FAULTS PASSED" if a >= .9 and b >= .5 and e >= .7 else "FAULTS MISSED", flush=True)


if __name__ == "__main__": main(*sys.argv[1:])
