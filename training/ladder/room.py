"""Does Muse solve more if it may think longer? Asks the ladder problems again that Muse did not finish within 16,000 words, now with up to 30,000. Only an exam, never training material.
python room.py FOLDER PORT LADDER.jsonl OUT.jsonl      waits until the practice beside it leaves the card free, then fills the free places.
Reading, fixed before the run: what counts are answers that are right AND longer than 16,000 words. Right within 16,000 is only the luck of a second try."""
import concurrent.futures as cf, json, re, sys, time, urllib.request
from pathlib import Path
import ladder, native, tasks
from answers import code_block
MOST, HIGHEST, TRIES = 30000, 2700, 2


def busy(port):
    X = re.findall(r"^vllm:num_requests_(?:running|waiting)\{[^}]*\} ([\d.e+]+)", urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=20).read().decode(), re.M); return sum(map(float, X)) if X else 999      # unknown counts as busy


def pick(P, B):
    cut = {r["id"] for r in B if r["arm"] == "Muse" and r["cls"] == "open" and r["end"] != "stop"}; return sorted((t for t in P if t["id"] in cut and t["rating"] <= HIGHEST), key=lambda t: t["rating"])


def summary(rows, n):
    late = sum(r["cls"] == "solved" and r["tokens"] > ladder.MOST for r in rows); early = sum(r["cls"] == "solved" and r["tokens"] <= ladder.MOST for r in rows); long = [r for r in rows if r["tokens"] > ladder.MOST or r["end"] != "stop"]
    print(f"ROOM: {n} problems, {len(rows)} answers | right within {ladder.MOST}: {early} | right between {ladder.MOST} and {MOST}: {late} of {len(long)} that needed more | wrong {sum(r['cls'] in ('wrong', 'slow') for r in rows)} | still cut off {sum(r['end'] != 'stop' for r in rows)}", flush=True)
    print("problems won only by more room:", sorted({(r["rating"], r["id"]) for r in rows if r["cls"] == "solved" and r["tokens"] > ladder.MOST} - {(r["rating"], r["id"]) for r in rows if r["cls"] == "solved" and r["tokens"] <= ladder.MOST}), flush=True); return early, late


def main(folder, port, book, out, talk=ladder.ask, judge=native.judge, load=busy, wait=10, free=72):
    folder = Path(folder); Q = pick(json.loads((folder / "tasks.json").read_text("utf-8")), [json.loads(l) for l in open(book, encoding="utf-8")]); print(len(Q), "problems wait for free places", flush=True); ladder.MOST, short = MOST, ladder.MOST; low = 0
    while low < 2: low = low + 1 if load(port) < free else 0; time.sleep(wait)
    print("starts", time.strftime("%H:%M"), flush=True); rows = []

    def one(t):
        try: r = talk(port, {"model": "muse"}, t, 3000)
        except Exception as e: print("no answer:", t["id"], type(e).__name__, str(e)[:90], flush=True); return
        c, why = ("open", "cut off") if r["end"] != "stop" else judge(t, json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8")), code_block(r["text"]))[:2]
        x = dict(id=t["id"], rating=t["rating"], cls=c, why=why) | r; rows.append(x); open(out, "a", encoding="utf-8").write(json.dumps(x) + "\n"); print(c, f"{t['rating']:.0f}", t["id"], r["tokens"], flush=True)
    with cf.ThreadPoolExecutor(64) as pool: list(pool.map(one, [t for _ in range(TRIES) for t in Q]))
    ladder.MOST = short; return summary(rows, len(Q))


if __name__ == "__main__": main(sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]); print("ROOM DONE")
