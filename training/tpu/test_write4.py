"""The writer against the trainer (muse4.reads, which was checked against the home trainer with real layers), with a tiny invented Muse: rings that run over, lanes that are filled again, both add-ons."""
import os, sys, time, types; from pathlib import Path
os.environ.setdefault("MUSE4_KIND", "float32")      # full precision: then both must agree to the last digit (in 16 bits this invented Muse rounds up to .2 apart)
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "home")]; import home, torch, jax, jax.numpy as jnp, muse4 as M, write4 as T
SMALL = "small" in sys.argv; WIDE, INNER, WORDS, L = 256, 512, 512, 8; home.Shape.near = 24; g = np.random.default_rng(1); SIZE = dict(q=(4096, WIDE), k=(256, WIDE), see=(4096, WIDE), o=(WIDE, 4096), gate=(INNER, WIDE), up=(INNER, WIDE), down=(WIDE, INNER))


def tiny():
    codes = lambda *s: jnp.asarray(g.integers(0, 256, s, np.uint8)); strong = lambda *s: jnp.asarray(g.normal(0, 2e-3, s), M.B16); f = lambda *s: jnp.asarray(g.uniform(.5, 1.5, s), jnp.float32)
    W = dict(codes={n: codes(L, r, c // 2) for n, (r, c) in SIZE.items()}, strength={n: strong(L, r, c // 32) for n, (r, c) in SIZE.items()}, v=jnp.asarray(g.normal(0, .06, (L, 256, WIDE)), M.B16), words=codes(WORDS, WIDE // 2), words_strength=strong(WORDS, WIDE // 32), last=f(WIDE), out=jnp.asarray(g.normal(0, 1.2, (WORDS, WIDE)), M.B16), much=.5)
    W |= {n: f(L, WIDE) for n in ("n1", "n2", "n3", "n4")} | {n: f(L, 128) for n in ("qn", "kn")}; pair = lambda r: {n: (jnp.asarray(g.normal(0, .05, (L, r, SIZE.get(n, (256, WIDE))[1])), jnp.float32), jnp.asarray(g.normal(0, .05, (L, SIZE.get(n, (256, WIDE))[0], r)), jnp.float32)) for n in M.PLACES.values()}
    return types.SimpleNamespace(W=W, old=jax.tree.map(lambda x: x.astype(M.B16), pair(4)), chip=jax.devices()[0]), pair(3)


if __name__ == "__main__":
    t0 = time.time(); net, new = tiny(); add = [{gg: tuple(torch.from_numpy(np.array(new[n][i][l])) for i in (0, 1)) for gg, n in M.PLACES.items()} for l in range(L)]; signs = dict(tail=[7, 8, 9, 10], eom=5, cap=60)
    jobs = [dict(id=k, start=[int(x) for x in g.integers(11, WORDS, int(n))], seed=100 + k) for k, n in enumerate((5, 30, 1, 12, 17, 3, 9))]; R = list(T.thoughts(net, add, jobs, signs, lanes=3, steps=7, longest=32, answer=4, small=SMALL)); assert sorted(r["id"] for r in R) == list(range(7))
    worst, ends = 0., 0
    for r in R:
        ids = r["start"] + r["thought"]; A, cut, n, part = M.lay([{"ids": ids, "from": len(r["start"]), "probes": [[len(ids) - 1, signs["tail"] + r["says"]]]}], 64); c = np.asarray(M.reads(net.W, net.old, new, *A, part))[:n]; m = len(r["thought"]); d = np.abs(c[:m] - np.array(r["chances"])); worst = max(worst, float(d.max())); ends += r["over"]; assert len(r["says"]) == 4 and (r["over"] or m == 60) and 5 not in r["thought"]
        full = jnp.asarray(ids + signs["tail"] + r["says"])[None]; k = full.shape[1]; pad = -k % 64; x = M.layers(net.W, net.old, new, M.enter(net.W, jnp.pad(full, ((0, 0), (0, pad)))), jnp.arange(k + pad)[None], jnp.where(jnp.arange(k + pad) < k, 0, -1)[None], jnp.arange(k + pad)[None], 64)[0]; y = M.words(net.W, x)[k - 5:k - 1]; short = float((y.max(-1) - y[jnp.arange(4), jnp.asarray(r["says"])]).max()); assert short <= (.3 if SMALL or M.B16 != jnp.float32 else 0), ("the answer is not the surest one", short)
        if r["id"] in (0, 4): again = next(T.thoughts(net, add, [dict(start=r["start"], seed=100 + r["id"])], signs, lanes=3, steps=7, longest=32, answer=4, small=SMALL)); same = next((k for k, (x, y) in enumerate(zip(again["thought"], r["thought"])) if x != y), len(r["thought"])); d = np.abs(np.array(again["chances"][:same]) - np.array(r["chances"][:same])); print(f"text {r['id']} alone in lane 0: the same {same} of {len(r['thought'])} words, chances at most {d.max():.4f} apart"); assert same >= (3 if SMALL else 8)      # the ring starts elsewhere, so 16-bit sums round differently and one word near a border can fall the other way
    print(f"{len(R)} thoughts, {sum(len(r['thought']) for r in R)} words, {ends} ended by themselves; chance of a word, writer against trainer: at most {worst:.4f} apart; {time.time() - t0:.0f} s"); assert worst < (.01 if M.B16 == jnp.float32 and not SMALL else .4)
    if SMALL: print("SAME (8 bits)"); sys.exit()
    e = R[2]["thought"][20]; Q = {r["id"]: r for r in T.thoughts(net, add, jobs, signs | dict(eom=e), lanes=3, steps=7, longest=32, answer=4, small=SMALL)}; cut = 0
    if M.B16 == jnp.float32:
        for r in R: t = r["thought"]; k = t.index(e) if e in t else 60; assert Q[r["id"]]["thought"] == t[:k] and Q[r["id"]]["over"] == (k < 60) and len(Q[r["id"]]["says"]) == 4; cut += k < 60
        assert cut; print(f"{cut} thoughts that say the closing word end there, and are asked for their answer")
    print("SAME")
