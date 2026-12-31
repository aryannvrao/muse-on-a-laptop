"""Practice and exam for the real Muse on the rented chip (writer: write4.py). The same problems and the same dice for both sides of an exam."""
import collections, gzip, json, math, random, re, time
import write4 as T
mean = lambda v: sum(v) / max(1, len(v))


def judged(r, K): a = re.sub(r"\D", "", b"".join(K[w] for w in r["says"]).decode("utf-8", "replace").split("}")[0]); return r | dict(said=a, right=a == r["answer"], chance=None)
def jobs(P, takes, seed=0): return [dict(id=p["id"], take=k, use=p["use"], hard=p["hard"], answer=p["answer"], key=p["key"], start=p["start"], seed=(1000 * int(p["id"].split("/")[1]) + k + seed) % 2 ** 31) for p in P for k in range(takes)]


def near(P, use, rating, many, done=()):
    """The problems Muse solves about half the time: only there both sides of a comparison can differ, and only there takes differ from each other"""
    return sorted((p for p in P.values() if p["use"] == use and p["id"] not in done), key=lambda p: (abs(p["hard"] - rating), p["id"]))[:many]


def write(net, add, J, signs, K, stop, lanes=128, until=None, name=None, say=print):
    R, last = [], [time.time()]

    def tell(on, done, words, s):
        if time.time() - last[0] > 60: last[0] = time.time(); say(f"{on} lanes write, {done} of {len(J)} thoughts, {sum(r['right'] for r in R)} right, {words / s:.0f} words a second", net.used())
    t0 = time.time()
    for r in T.thoughts(net, add, J, signs, lanes=lanes, stop=stop, say=tell, until=until): R.append(judged(r, K))
    n = sum(len(r["thought"]) for r in R); say(f"{len(R)} thoughts in {(time.time() - t0) / 60:.1f} minutes, {n / (time.time() - t0):.0f} words a second: {mean([r['right'] for r in R]):.1%} right, {mean([r['over'] for r in R]):.0%} ended by themselves, {n / max(1, len(R)):.0f} words each")
    if name:
        with gzip.open(name, "wt", encoding="utf-8") as f: f.write(json.dumps(signs) + "\n"); [f.write(json.dumps({k: v for k, v in r.items() if k not in ("chances", "seed")}) + "\n") for r in R]
        print("FETCH", name, flush=True)
    return R


def compare(A, B):
    """Both sides on the same problems and dice -> gain in points with its 95% interval (problems are drawn, not thoughts)"""
    a, b = ({(r["id"], r["take"]): r for r in R} for R in (A, B)); by = collections.defaultdict(list); [by[k[0]].append((float(a[k]["right"]), float(b[k]["right"]), len(a[k]["thought"]), len(b[k]["thought"]), a[k]["over"], b[k]["over"])) for k in a if k in b]; V = [[mean(c) for c in zip(*v)] for v in by.values()]; dice = random.Random(1)
    def interval(d): m = sorted(mean(dice.choices(d, k=len(d))) for _ in range(4000)); return f"{100 * mean(d):+.1f} ({100 * m[100]:+.1f} to {100 * m[3899]:+.1f})"
    w = mean([v[2] for v in V]); return f"{len(V)} problems, {len(set(a) & set(b))} thoughts a side: {mean([v[0] for v in V]):.1%} -> {mean([v[1] for v in V]):.1%} right, {interval([v[1] - v[0] for v in V])} points; words {interval([(v[3] - v[2]) / w for v in V])}%; ended by themselves {mean([v[4] for v in V]):.0%} -> {mean([v[5] for v in V]):.0%}"
