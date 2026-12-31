import time; S4 = home.Shape(); add = home.fresh_add_on(S4, 16, "cpu", 1); L = sorted((school.lesson(r, SIGNS, 300) for r in ROWS[:40]), key=lambda x: -len(x["ids"]))
for b in (1, 2, 2, 2, 3, 3):
    pack = L[:b]; n = sum(len(x["ids"]) + sum(len(w) for _, w in x["probes"]) for x in pack); t = time.time()
    try: _, a, z = M.step(net, add, pack, lambda said: [[.1 / 8000] * len(c) for c, _ in said])
    except Exception as x: print(f"{b} at once: {type(x).__name__} {str(x)[:900]}", flush=True); break
    g = sum(float(p.grad.norm()) ** 2 for v in add.values() for q in v.values() for p in q if p.grad is not None) ** .5; print(f"{b} thoughts of {len(pack[0]['ids'])} words: read {a:.1f} s, back {z:.1f} s = {n / (a + z):.0f} words a second, slope {g:.4g}", net.used(), flush=True)
# end
