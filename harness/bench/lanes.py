"""How fast are 1, 2 and 4 thoughts at once on this laptop? (loop round 5, for race.py) Mark, fixed on 28 December: four together at least 1.8 times as fast as one.
Only when nobody plays or uses Muse. Starts Muse through the guard of engine.py, so it refuses if the graphics memory is not free, and stops only the engine it started itself.
python bench/lanes.py [WORDS] [ORDER]      ORDER 4141 = engine for four, for one, for four, for one: the first run of 28 December gave 11.3 and 16.9 for one thought alone, so once is not enough"""
import os, subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import engine as E
ASK = ["Find the number of ways to tile a 3 by n board with dominoes and prove your recurrence.", "Given n points on a line, choose k of them so that the smallest distance is as large as possible. Design the fastest method and prove it.", "A tree with n vertices: count the pairs of vertices whose distance is a multiple of 3. Design a fast method.", "Given a string, find the longest piece that reads the same backwards. Explain two methods and compare them."]


def busy():
    names = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True, errors="replace").stdout.lower(); return [n for n in ("cod.exe", "sp26-cod.exe", "llama-server.exe") if n in names]


def battery():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Battery).EstimatedChargeRemaining"], capture_output=True, text=True).stdout.strip(); return int(r) if r.isdigit() else 100


def many(k, words, first=0):
    out = [None] * k; go = threading.Barrier(k)

    def one(i):
        go.wait(); r = E.Engine(lane=i).chat([dict(role="user", content=ASK[(first + i) % len(ASK)])], effort="xhigh", max_tokens=words, think_max=words); out[i] = r["timings"]
    T = [threading.Thread(target=one, args=(i,)) for i in range(k)]; [t.start() for t in T]; [t.join() for t in T]
    n = sum(t["predicted_n"] for t in out); slow = max(t["predicted_ms"] for t in out) / 1000; print(f"   {k} at once: {n} words, {n / slow:.1f} per second together, {n / slow / k:.1f} each", flush=True); return n / slow


def main(words=400, order="14"):
    b = busy(); assert not b, f"something is running: {b}"; assert battery() > 45, "battery"; R = {}
    for lanes in map(int, str(order)):
        E.LANES = lanes; e = E.Engine(); print(f"start for {lanes}: {e.up():.0f} s, lanes {E.LANES}, conversation {E.CTX}", flush=True); assert E.LANES == lanes, "the guard gave fewer lanes"
        try:
            many(1, 60)      # warm
            one = [many(1, words, i) for i in range(len(ASK))]; R.setdefault((lanes, 1), []).append(len(one) / sum(1 / x for x in one))      # the same questions one after the other
            for k in (2, 4):
                assert not {"cod.exe", "sp26-cod.exe"} & set(busy()), "a game was started"
                if k <= lanes: R.setdefault((lanes, k), []).append(many(k, words))
        finally: print("stopped:", e.down(), flush=True); time.sleep(5)
    print({f"engine for {l}, {k} at once": [round(x, 1) for x in v] for (l, k), v in R.items()}); m = lambda k: sum(R[k]) / len(R[k])
    if (4, 4) in R and (1, 1) in R: x = m((4, 4)) / max(m((1, 1)), m((4, 1))); print(f"four together / the better one alone: {x:.2f} -> {'WORTH IT' if x >= 1.8 else 'TOO SLOW'}")


if __name__ == "__main__": main(*map(int, sys.argv[1:3]))
