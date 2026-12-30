"""Old Muse against the Muse after a school night, on problems neither has practised: same problems, same dice, blocks in turn, so that both sides saw the same laptop.
python exam.py FOLDER NEW_ADD_ON UNTIL(HH:MM) [BLOCK] [LANES] [CAP]    |    python exam.py judge FOLDER
Marks (29 December, before any run): SMARTER = right answers up by 3 points or more and the 95% interval leaves out 0; a gain without that is repeated on the next problems; FASTER = at most 2 points fewer and 10% fewer words, interval below 0."""
import datetime as D, json, os, random, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; mean = lambda v: sum(v) / max(1, len(v))


def read(f): return {(r["id"], r["take"]): r for r in map(json.loads, open(f, encoding="utf-8")) if r["take"] >= 0} if Path(f).exists() else {}


def judge(folder):
    A, B = (read(Path(folder, f"{s}.jsonl")) for s in ("old", "new")); K = sorted(set(A) & set(B)); R = random.Random(1)
    if not K: return print("nothing to compare yet")
    def interval(d): m = sorted(mean(R.choices(d, k=len(d))) for _ in range(4000)); return mean(d), m[100], m[3899]
    a, b = ([S[k]["right"] for k in K] for S in (A, B)); d, w = interval([y - x for x, y in zip(a, b)]), interval([(len(B[k]["thought"]) - len(A[k]["thought"])) / mean([len(A[j]["thought"]) for j in K]) for k in K]); c = interval([B[k]["chance"] - A[k]["chance"] for k in K])
    print(f"{len(K)} problems: old {mean(a):.1%}, new {mean(b):.1%} ({100 * d[0]:+.1f} points, {100 * d[1]:+.1f} to {100 * d[2]:+.1f}); chance of the right answer at the end {100 * c[0]:+.1f} ({100 * c[1]:+.1f} to {100 * c[2]:+.1f}); words {100 * w[0]:+.0f}% ({100 * w[1]:+.0f} to {100 * w[2]:+.0f}); ended by itself {mean([A[k]['over'] for k in K]):.0%} / {mean([B[k]['over'] for k in K]):.0%}")
    print("EXAM:", "SMARTER" if d[0] >= .03 and d[1] > 0 else "FASTER" if d[0] >= -.02 and w[0] <= -.1 and w[2] < 0 else "no proof" + (", repeat on the next problems" if d[0] >= .03 else ""))


def main(folder, new, until, block=24, lanes=8, cap=3000):
    folder, block = Path(folder), int(block); folder.mkdir(parents=True, exist_ok=True); h, m = map(int, until.split(":")); end = D.datetime.now().replace(hour=h, minute=m, second=0); end += D.timedelta(days=end < D.datetime.now()); left = lambda: (end - D.datetime.now()).total_seconds() / 60
    for n in range(block, 10 ** 6, block):
        for side in (("old", "new") if n // block % 2 else ("new", "old")):
            if left() < 12: print("time is up"); return judge(folder)
            env = {**os.environ, **({"HOME_ADD_ON": str(Path(new).resolve())} if side == "new" else {})}; r = subprocess.run([sys.executable, "-X", "utf8", "-u", str(HERE / "practice.py"), str(folder / f"{side}.jsonl"), str(left() - 4), str(lanes), "1", str(cap), "exam", str(n)], env=env); assert r.returncode == 0, f"the {side} side stopped with {r.returncode}"; time.sleep(20)
        judge(folder)
        if n >= sum(json.loads(l)["use"] == "exam" for l in open(HERE / "problems/chosen.jsonl", encoding="utf-8")): return print("no problems left")


if __name__ == "__main__": judge(sys.argv[2]) if sys.argv[1] == "judge" else main(*sys.argv[1:])
