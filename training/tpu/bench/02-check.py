import math, time; some = [r for r in ROWS if r["chance"] and .02 < r["chance"] < .98][:8] + [r for r in ROWS if not r["over"]][:4]; L = sorted((school.lesson(r, SIGNS, 300) for r in some), key=lambda x: len(x["ids"])); far = []
for b in (1, 2, 2, 3):
    pack = L[:b]; L = L[b:]; t = time.time()
    try: said, a, _ = M.step(net, {}, pack, None)
    except Exception as x: print(f"{b} at once: {type(x).__name__} {str(x)[:600]}", flush=True); break
    n = sum(len(x["ids"]) + sum(len(w) for _, w in x["probes"]) for x in pack); e = [(math.exp(float(p[-1][-x["key"]:-1].sum())), x["engine"]) for x, (_, p) in zip(pack, said)]; far += [abs(u - v) for u, v in e if v is not None]; print(f"{b} thoughts, {n} words read in {a:.1f} s = {n / a:.0f} words a second; chance here / engine at home: {' '.join(f'{u:.3f}/{v:.3f}' for u, v in e if v is not None)}", net.used(), flush=True)
print(f"CHECK: {sum(far) / len(far):.4f} apart on average, at most {max(far):.4f}", flush=True)
# end
