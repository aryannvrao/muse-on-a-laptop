"""Muse WRITES on one TPU chip, from the packed 4-bit file of muse4.py: many thoughts at once, a finished one is replaced by the next at once. 31 December 2026.
One clock for all lanes: every step puts one word per lane into the same place of the memory (a ring), so the memory changes at one place only and never has to be copied. How old a place is tells whether it belongs to the lane's present text.
Prompts need no program of their own: a new lane is simply fed its prompt word by word, together with the others that are writing (200 of 2,800 steps).
As practice.py at home: temperature 1, top_k 64, top_p .95, min_p .05 (the engine's own), at most `cap` words of thought; then, or when the thought is over, the tail is put in and the answer is read off with the surest words."""
import functools, time
import numpy as np
import jax, jax.numpy as jnp
from jax import lax
import home, muse4 as M


def room(L, lanes, most, small=True, near=None):
    """The memory: near layers keep `near` words, far ones all. small: 8 bits a number and one strength for 128 of them, half the room and so twice the lanes"""
    near = near or home.Shape.near; C = {a + c: jnp.zeros((n, lanes, r, 256), jnp.int8 if small else M.B16) for a, n, r in (("n", L - L // 4, near), ("f", L // 4, most)) for c in "kv"}
    return C | ({a + c + "s": jnp.zeros((n, 2, lanes, r), M.B16) for a, n, r in (("n", L - L // 4, near), ("f", L // 4, most)) for c in "kv"} if small else {}) | dict(now=jnp.zeros((), jnp.int32))


def choose(y, seed, at, first=64, share=.95, least=.05):
    """One word per lane by the dice; the dice depend on the text and the place only, not on the lane"""
    top, i = lax.top_k(y, first); p = jax.nn.softmax(top, -1); ok = (jnp.cumsum(p, -1) - p < share) & (p >= least * p[:, :1]); key = jax.vmap(lambda s, a: jax.random.fold_in(jax.random.key(s), a))(seed, at)
    return jnp.take_along_axis(i, jax.vmap(jax.random.categorical)(key, jnp.where(ok, top, -jnp.inf))[:, None], 1)[:, 0], i[:, 0]


def pass_(W, old, add, C, word, size):
    """One word per lane through all layers -> state (lanes, wide), memory. size: words before it in its text = its place"""
    cos, sin = M.angles(size[:, None]); b = len(word)

    def four(z, g):
        x, C = z
        for i in range(4):
            far = i == 3; a, c, row = ("fk", "fv", g) if far else ("nk", "nv", 3 * g + i); r = C[a].shape[2]; slot = C["now"] % r; sees = ((slot - jnp.arange(r)) % r <= size[:, None])[:, None, None]

            def look(q, k, v):
                kind, one = q.dtype, {}
                for n, u in ((a, k), (c, v)):
                    if n + "s" in C: u = u[:, 0].astype(jnp.float32); m = jnp.maximum(jnp.abs(u).max(-1, keepdims=True) / 127, 1e-9); u = jnp.rint(u / m).astype(jnp.int8); C[n + "s"] = lax.dynamic_update_slice(C[n + "s"], m[..., 0].T[None, :, :, None].astype(M.B16), (row, 0, 0, slot)); one[n] = lax.dynamic_index_in_dim(C[n + "s"], row, keepdims=False).transpose(1, 0, 2)[:, :, None].astype(jnp.float32)
                    C[n] = lax.dynamic_update_slice(C[n], u.reshape(1, b, 1, 256), (row, 0, slot, 0))
                k, v = (lax.dynamic_index_in_dim(C[n], row, keepdims=False).reshape(b, r, 2, 128).astype(kind) for n in (a, c)); s = jnp.einsum("bgnh,btgh->bgnt", q[:, 0], k).astype(jnp.float32) * 128 ** -.5 * one.get(a, 1.)
                return jnp.einsum("bgnt,btgh->bgnh", (jax.nn.softmax(jnp.where(sees, s, -1e30), -1) * one.get(c, 1.)).astype(kind), v).reshape(b, 1, -1)
            C = dict(C); x = M.block(x, *M.layer(W, old, add, 4 * g + i), far, cos, sin, look)
        return (x, C), None
    (x, C), _ = lax.scan(four, (M.enter(W, word)[:, None], C), jnp.arange(W["n1"].shape[0] // 4)); return x[:, 0], C | dict(now=C["now"] + 1)


@functools.partial(jax.jit, static_argnames=("steps", "cap", "eom"), donate_argnames="C")
def write(W, old, add, C, t, tail, steps, cap, eom):
    """t: word, size, j (place in the tail, -1 before it), seed, prompt, length (all per lane) -> memory, t, and per step: word, its chance, j"""
    def step(z, _):
        C, t = z; x, C = pass_(W, old, add, C, t["word"], t["size"]); y = M.words(W, x); n = t["size"] + 1; dice, best = choose(y, t["seed"], n); early = n < t["length"]
        j = jnp.where(early, -1, jnp.where(t["j"] >= 0, t["j"] + 1, jnp.where((dice == eom) | (n >= t["length"] + cap), 0, -1)))
        w = jnp.where(early, jnp.take_along_axis(t["prompt"], jnp.minimum(n, t["prompt"].shape[1] - 1)[:, None], 1)[:, 0], jnp.where(j < 0, dice, jnp.where(j < len(tail), tail[jnp.clip(j, 0, len(tail) - 1)], best)))
        return (C, t | dict(word=w, size=n, j=j)), (w, jnp.take_along_axis(jax.nn.log_softmax(y, -1), w[:, None], 1)[:, 0], j, (t["j"] < 0) & (j == 0) & (dice == eom))
    (C, t), out = lax.scan(step, (C, t), None, steps); return C, t, out


def thoughts(net, add, jobs, signs, lanes=64, steps=32, longest=512, answer=16, most=None, stop=None, say=None, until=None, small=True):
    """jobs: dicts with start (word numbers) and seed; more keys are handed through. signs: tail, eom, cap. stop: the words that end an answer. -> yields every job with thought, over (ended by itself), says (the answer's words) and chances (one per word of the thought), in the order they are finished"""
    L, cap, tail = net.W["n1"].shape[0], signs["cap"], np.asarray(signs["tail"], np.int32); most = most or -(-(longest + cap + len(tail) + answer) // 128) * 128; put = functools.partial(jax.device_put, device=net.chip); C = jax.jit(room, static_argnums=(0, 1, 2, 3))(L, lanes, most, small); jobs = iter(jobs); stop = set(stop or ())
    new = add and {n: tuple(put(np.stack([M.host(add[l][gg][i]) for l in range(L)])) for i in (0, 1)) for gg, n in M.PLACES.items()} or None; t = dict(word=np.zeros(lanes, np.int32), size=np.zeros(lanes, np.int32), j=np.full(lanes, 10 ** 6, np.int32), seed=np.zeros(lanes, np.uint32), prompt=np.zeros((lanes, longest), np.int32), length=np.ones(lanes, np.int32)); on, W, P, t0, count = [None] * lanes, None, None, time.time(), [0, 0]
    while True:
        for b in range(lanes):
            if on[b] is None and (until is None or time.time() < until) and (job := next(jobs, None)):
                s = job["start"]; assert len(s) <= longest; t["prompt"][b, :len(s)] = s; t["length"][b], t["size"][b], t["word"][b], t["j"][b], t["seed"][b] = len(s), 0, s[0], -1, job["seed"]; on[b] = dict(job=job, thought=[], chances=[], says=[], over=False)
        if not any(on): return
        C, t, out = write(net.W, net.old, new, C, {k: put(v) for k, v in t.items()}, put(tail), steps, cap, signs["eom"]); t = {k: np.array(v) for k, v in t.items()}; w, p, j, own = map(np.asarray, out); size = t["size"]
        for b, o in enumerate(on):
            if o is None: continue
            for k in range(steps):
                n = int(size[b]) - steps + 1 + k      # the place of this word in its text
                if n < t["length"][b]: continue
                if j[k, b] < 0: o["thought"].append(int(w[k, b])); o["chances"].append(float(p[k, b]))
                else:
                    o["over"] |= bool(own[k, b])
                    if j[k, b] >= len(tail): o["says"].append(int(w[k, b]))
                    if o["says"] and (o["says"][-1] in stop or len(o["says"]) >= answer): break
            if o["says"] and (o["says"][-1] in stop or len(o["says"]) >= answer): count[0] += 1; count[1] += len(o["thought"]); on[b] = None; yield o["job"] | {k: o[k] for k in ("thought", "over", "says", "chances")}
        if say: say(sum(o is not None for o in on), count[0], count[1] + sum(len(o["thought"]) for o in on if o), time.time() - t0)
