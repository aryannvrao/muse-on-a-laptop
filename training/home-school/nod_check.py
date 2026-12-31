"""Does the nodding teacher punish Muse for turning back? (30 December 2026; reason: https://neurips.cc/virtual/2026/loc/atlanta/poster/152392, there thinking models lose up to 17% because their teacher punishes "wait" and "let me check".)
Rebuilds from the finished lesson which reading belongs to which thought and compares the nods of passages with a turn against those without, inside the same thought.
READING, written before the first look: PUNISHED if passages with a turn get at least .02 less and the 95% interval (draws over problems) leaves out 0. Then the next lesson gives turning passages at least the nod of the thought's average.
python nod_check.py SETTINGS.json      python of the home school (torch), processor only"""
import collections, json, random, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), "SCRATCH/why"]
import school as S      # before torch, see home.py
import torch
from text import text
TURN = re.compile(r"\b(?:wait|hmm|but wait|actually|let me (?:re-?check|check|verify|re-?consider|recompute)|double-?check|recheck|not (?:right|correct)|mistake|wrong|on second thought|alternatively)\b", re.I); mean = lambda v: sum(v) / max(1, len(v))


def main(f):
    s = S.FIXED | json.loads(Path(f).read_text("utf-8")); R = [json.loads(l) for l in open(s["tries"], encoding="utf-8")]; signs = R[0]; full = collections.Counter(r["id"] for r in R[1:]); R = [r for r in R[1:] if full[r["id"]] > 1]; O = S.others(R); back = set(list(dict.fromkeys(r["id"] for r in R))[s["hold"] - 1::s["hold"]]) if s["hold"] else {r["id"] for r in R if r["use"] == "held"}
    learn = [x for x in (S.lesson(r, signs, s["every"]) for r in R) if x["id"] not in back]; random.Random(s["seed"]).shuffle(learn); z = torch.load(Path(s["out"]) / "state.pt", map_location="cpu", weights_only=False); critic = S.Critic(); critic.w = z["w"]; X, at, by = z["X"], 0, collections.defaultdict(list); n = [0, 0]
    for x in [x for p in S.packs(learn, s["flight"])[:z["done"]] for x in p]:
        rows = X[at:at + len(x["probes"])]; at += len(rows); assert all(abs(r[3] - q) < 1e-9 for r, q in zip(rows, x["room"])), "a reading does not belong to this thought"
        V = [1 / (1 + 2.718281828459045 ** -r[1]) for r in rows]; g = S.nods(critic(V, O[x["id"], x["take"]], x["room"], x["right"]), s["lam"]); words = [text(x["ids"][a + 1:b + 1]) for (a, _), (b, _) in zip(x["probes"], x["probes"][1:])]; turn = [bool(TURN.search(w)) for w in words]
        if any(turn) and not all(turn): by[x["id"]].append(mean([v for v, t in zip(g, turn) if t]) - mean([v for v, t in zip(g, turn) if not t])); n[0] += sum(turn); n[1] += len(turn) - sum(turn)
    assert at == len(X); D = [mean(v) for v in by.values()]; rng = random.Random(1); B = sorted(mean(rng.choices(D, k=len(D))) for _ in range(4000)); d, lo, hi = mean(D), B[100], B[3899]
    print(f"NOD CHECK: {sum(map(len, by.values()))} thoughts on {len(D)} problems, {n[0]} passages with a turn, {n[1]} without | nod of turning passages {d:+.4f} against the others (95% {lo:+.4f} to {hi:+.4f}) | {'PUNISHED' if d <= -.02 and hi < 0 else 'NOT PUNISHED'}")


if __name__ == "__main__": main(sys.argv[1])
