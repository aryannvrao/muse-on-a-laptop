import json, time, teach4 as Q; say = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True); full = school.collections.Counter(r["id"] for r in ROWS); odd = school.disputed(ROWS); R = [r for r in ROWS if full[r["id"]] > 1 and r["id"] not in odd]; O = school.others(R); L = [school.lesson(r, SIGNS, 300) for r in R]; names = list(dict.fromkeys(x["id"] for x in L)); part = {i: k % 2 for k, i in enumerate(names)}; DONE = {}
say(len(L), "thoughts on", len(names), "problems"); t0 = time.time(); BEFORE = Q.read(net, {}, L, 2, say); e = [abs(Q.math.exp(float(BEFORE[Q.key(x)][1][-1][-x["key"]:-1].sum())) - x["engine"]) for x in L if x["engine"] is not None]; say(f"all read in {(time.time() - t0) / 60:.1f} minutes; chance of the right answer, here against the engine at home: {Q.mean(e):.4f} apart, at most {max(e):.3f}")


def trial(kind, rate, **k):
    """Learn from one half of the problems, look at the other half; then the other way round: every problem is held back once"""
    E, t0 = {}, time.time()
    for f in (0, 1):
        A, B = [x for x in L if part[x["id"]] != f], [x for x in L if part[x["id"]] == f]; W, _ = Q.worth(A, BEFORE, O, kind); add, opt, push = Q.teach(net, A, W, rate, say=say, **k); after = Q.read(net, add, B, 2); own = Q.read(net, add, A[:40], 2); e, d, v = Q.proof(B, BEFORE, after, O); E |= e; m, t = Q.t(list(e.values())); p, u = Q.t(list(Q.proof(A[:40], BEFORE, own, O)[0].values()))
        say(f"{kind} {rate:g} {k or ''} half {f}: held-back problems {100 * m:+.2f} points (t {t:.2f}), practised ones {100 * p:+.2f} (t {u:.2f}), thoughts {d:+.2f} likelier, chance on the way {v[0]:.4f} -> {v[1]:.4f}, push {Q.mean(push):.3f}")
    DONE[f"{kind} {rate:g} {k or ''}"] = E; m, t = Q.t(list(E.values())); say(f"RESULT {kind} {rate:g} {k or ''}: right answers on held-back problems {100 * m:+.2f} points expected (t = {t:.2f}, {sum(x > 0 for x in E.values())} of {len(E)} problems up), {(time.time() - t0) / 60:.0f} minutes"); json.dump(DONE, open("/content/which-lesson.json", "w")); print("FETCH /content/which-lesson.json", flush=True)
# end
