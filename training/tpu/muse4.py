"""Muse from its 4-bit file on ONE rented TPU chip (Colab v6e-1, 32 GB): the same step as home.py, so that school.py runs unchanged. 31 December 2026.
The packed weights stay packed on the chip (14.1 GB) and every layer is unpacked when its turn comes. All 52 layers run in one loop; two numbers differ between them: how far a layer sees, and whether it knows positions.
The add-on that learns, Adam and all marks stay in torch on the ordinary processor (as at home); the chip gets the add-on and hands back its slopes.
    import home, muse4; net = muse4.Tpu(FILE, old=ADD_ON); home.step = muse4.step      -> school.main(settings, net=net, old={})"""
import concurrent.futures as cf, functools, math, os, time
import numpy as np
import torch, home
import jax, jax.numpy as jnp
from jax import lax

FOUR = dict(attn_q="q", attn_k="k", attn_gate="see", attn_output="o", ffn_gate="gate", ffn_up="up", ffn_down="down"); PLACES = FOUR | dict(attn_v="v"); B16 = getattr(jnp, os.environ.get("MUSE4_KIND", "bfloat16")); TIMES = 1e4      # TIMES: slopes are made larger inside the 16-bit part
LINE = [float(x) for x in np.float32(np.polyfit(np.arange(16) - 7.5, home.CODES, 5))]      # the 16 values of a 4-bit code as a curve; rounded, it hits every one exactly (checked in Tpu.__init__). A table would be slow on this chip
again = functools.partial(jax.checkpoint, prevent_cse=False)
host = lambda t: np.asarray(t.detach().float().numpy()) if t.dtype != torch.bfloat16 else t.detach().contiguous().view(torch.int16).numpy().view(np.dtype(jnp.bfloat16))      # torch -> numpy, bfloat16 stays


def split4(b, rows, cols):
    """The bytes of an IQ4_XS matrix -> codes (rows, cols / 2), strengths (rows, cols / 32) in bfloat16"""
    b = b.reshape(rows, cols // 256, 136); i = np.arange(8); d = b[..., :2].copy().view(np.float16).astype(np.float32); high = b[..., 2].astype(np.int32) | b[..., 3].astype(np.int32) << 8
    s = d * ((b[..., 4:8].astype(np.int32)[..., i // 2] >> 4 * (i % 2) & 15 | (high[..., None] >> 2 * i & 3) << 4) - 32); return b[..., 8:].reshape(rows, cols // 2), s.reshape(rows, cols // 32).astype(B16)


# ---- the formulas, for several texts at once: x (texts, words, wide)
def value(q):
    x = q.astype(jnp.float32) - 7.5; y = jnp.full_like(x, LINE[0])
    for c in LINE[1:]: y = y * x + c
    return jnp.rint(y).astype(B16)


def unpack(codes, strength): s = jnp.repeat(strength, 16, -1); return jnp.concatenate([value(codes & 15) * s, value(codes >> 4) * s], -1)      # columns: first all low halves, then all high ones; see mixed()
def mixed(y): b = y.reshape(*y.shape[:-1], -1, 2, 16); return jnp.concatenate([b[..., i, :].reshape(*y.shape[:-1], -1) for i in (0, 1)], -1)      # what a matrix reads, in the same order
def sorted_back(y): b = y.reshape(*y.shape[:-1], 2, -1, 16); return jnp.moveaxis(b, -3, -2).reshape(y.shape)
def norm(x, w=None, eps=1e-5): y = x.astype(jnp.float32); y = y * lax.rsqrt(jnp.mean(y * y, -1, keepdims=True) + eps); return (y if w is None else y * w).astype(x.dtype)
def turned(x, cos, sin): y = x.astype(jnp.float32).reshape(*x.shape[:-1], -1, 2); p, q = y[..., 0], y[..., 1]; return jnp.stack([p * cos - q * sin, p * sin + q * cos], -1).reshape(x.shape).astype(x.dtype)


def attend(q, k, v, at, own, last, near, part):
    """q (texts, words, 2, 16, 128); k, v (texts, words, 2, 128). own: 0 = the text, 1.. = a question put into it, -1 = filling; a question sees the text up to `last` and itself."""
    n = q.shape[1]; assert n % part == 0, (n, part); far = at[:, None, :]

    @again
    def some(first):
        cut = lambda t: lax.dynamic_slice_in_dim(t, first, part, 1); a, g, m = cut(at)[..., None], cut(own)[..., None], cut(last)[..., None]; o = own[:, None, :]
        sees = ((o == 0) & (far <= m) | (o != 0) & (o == g) & (far <= a)) & (a - far < near); s = jnp.einsum("bsgnh,btgh->bgnst", cut(q), k).astype(jnp.float32) * q.shape[-1] ** -.5
        return jnp.einsum("bgnst,btgh->bsgnh", jax.nn.softmax(jnp.where(sees[:, None, None], s, -1e30), -1).astype(v.dtype), v)
    y = jnp.moveaxis(lax.map(some, jnp.arange(0, n, part)), 0, 1); return y.reshape(q.shape[0], n, -1)


def block(x, w, adds, far, cos, sin, look):
    """One layer. w: name -> matrix (output, input in mixed order) and norms; adds: [(name -> (A, B), strength)]; look(q, k, v): who sees whom"""
    def go(n, y):
        z = y @ w["v"].T if n == "v" else mixed(y) @ w[n].T
        for a, m in adds: z = z + (y @ a[n][0].astype(y.dtype).T) @ a[n][1].astype(y.dtype).T * jnp.asarray(m, y.dtype)
        return z
    b, n, _ = x.shape; y = norm(x, w["n1"]); q = norm(go("q", y).reshape(b, n, 2, 16, 128), w["qn"]); k = norm(go("k", y).reshape(b, n, 2, 128), w["kn"]); v = go("v", y).reshape(b, n, 2, 128)
    c, s = (jnp.where(far, still, t) for t, still in ((cos, 1.), (sin, 0.))); q = turned(q, c[:, :, None, None], s[:, :, None, None]); k = turned(k, c[:, :, None], s[:, :, None])
    z = look(q, k, v) * jax.nn.sigmoid(go("see", y)); x = x + norm(go("o", z), w["n2"], 1e-8)
    y = norm(x, w["n3"]); return x + norm(go("down", jax.nn.silu(go("gate", y)) * go("up", y)), w["n4"], 1e-8)


def angles(at): a = at.astype(jnp.float32)[..., None] * jnp.asarray(home.Shape.base ** (-np.arange(0, 128, 2) / 128), jnp.float32); return jnp.cos(a), jnp.sin(a)
def pick(t, l): return jax.tree.map(lambda u: lax.dynamic_index_in_dim(u, l, keepdims=False), t)


def layer(W, old, add, l):
    """Unpacks layer l -> (its matrices, its add-ons)"""
    return {n: unpack(pick(W["codes"][n], l), pick(W["strength"][n], l)) for n in FOUR.values()} | {n: pick(W[n], l) for n in ("v", "n1", "n2", "n3", "n4", "qn", "kn")}, [(pick(t, l), m) for t, m in ((old, W.get("much")), (add, 1.)) if t is not None]


def layers(W, old, add, x, at, own, last, part):
    cos, sin = angles(at); L = W["n1"].shape[0]

    @again
    def one(x, l):
        far = l % 4 == 3; return block(x, *layer(W, old, add, l), far, cos, sin, lambda q, k, v: attend(q, k, v, at, own, last, jnp.where(far, 1 << 30, home.Shape.near), part)), None
    return lax.scan(one, x, jnp.arange(L))[0]


def words(W, x): y = (norm(x, W["last"]) @ W["out"].T).astype(jnp.float32); return home.Shape.soft * jnp.tanh(y * (home.Shape.times / home.Shape.soft))      # state -> one number per word


def chances(W, x, spots, want, piece=256):
    """The log chance of word want[i] after the state x[spots[i]]. spots count through all texts"""
    x = x.reshape(-1, x.shape[-1])

    @again
    def some(z):
        i, w = z; y = words(W, x[i]); return jnp.take_along_axis(jax.nn.log_softmax(y, -1), w[:, None], -1)[:, 0]
    return lax.map(some, (spots.reshape(-1, piece), want.reshape(-1, piece))).reshape(-1)


def enter(W, ids): return norm(sorted_back(unpack(W["words"][ids], W["words_strength"][ids])))


@functools.partial(jax.jit, static_argnames="part")
def reads(W, old, add, ids, at, own, last, spots, want, part): return chances(W, layers(W, old, add, enter(W, ids), at, own, last, part), spots, want)


@functools.partial(jax.jit, static_argnames="part")
def slopes(W, old, add, ids, at, own, last, spots, want, weight, part):
    return jax.grad(lambda a: -TIMES * jnp.sum(weight * chances(W, layers(W, old, a, enter(W, ids), at, own, last, part), spots, want)))(add)


# ---- the doors that school.py uses
def less(m, words):
    """For tests: Muse with only the first words of its word tables."""
    for n in ("output.weight", "token_embd.weight") if words else (): d, t, at, size = m.T[n]; m.T[n] = (d[0], words, *d[2:]), t, at, size // d[1] * words


class Tpu:
    def __init__(s, path=home.FILE, old=None, layers=None, dev=None, words=None):      # layers, words: only so many, for tests
        assert (np.rint(np.polyval(np.float32(LINE), np.float32(np.arange(16) - 7.5))) == np.array(home.CODES)).all()
        t0 = time.time(); m = home.Muse(path, dev="cpu"); s.shape, s.dev, s.kind, s.chip = m.shape, "cpu", torch.float32, dev or jax.devices()[0]; L = layers or s.shape.layers; s.shape.layers = L; raw = np.memmap(path, np.uint8, "r"); put = lambda t: jax.device_put(t, s.chip)
        less(m, words); at = lambda n: m.T[n + ".weight"]; piece = lambda n, a=0, b=None: raw[at(n)[2]:at(n)[2] + at(n)[3]].reshape(at(n)[0][1], -1)[a:b]; s.W = W = dict(codes={}, strength={}); pool = cf.ThreadPoolExecutor(min(16, os.cpu_count()))
        for gg, n in FOUR.items():
            d = at(f"blk.0.{gg}")[0]; C, S = np.empty((L, d[1], d[0] // 2), np.uint8), np.empty((L, d[1], d[0] // 32), np.dtype(B16))
            def fill(l): C[l], S[l] = split4(piece(f"blk.{l}.{gg}"), d[1], d[0])
            list(pool.map(fill, range(L))); W["codes"][n], W["strength"][n] = put(C), put(S); del C, S
        W["v"] = put(np.stack(list(pool.map(lambda l: host(m.unpack(13, torch.from_numpy(piece(f"blk.{l}.attn_v").reshape(-1).copy()), 6656)), range(L)))))
        for n, gg in dict(n1="attn_norm", n2="post_attention_norm", n3="ffn_norm", n4="post_ffw_norm", qn="attn_q_norm", kn="attn_k_norm").items(): W[n] = put(np.stack([raw[at(f"blk.{l}.{gg}")[2]:at(f"blk.{l}.{gg}")[2] + at(f"blk.{l}.{gg}")[3]].view(np.float32) for l in range(L)]))
        n = at("output")[0][1]; C, S = split4(piece("token_embd"), n, 6656); W["words"], W["words_strength"] = put(C), put(S); d = at("output_norm"); W["last"] = put(np.array(raw[d[2]:d[2] + d[3]].view(np.float32)))
        W["out"] = put(np.concatenate(list(pool.map(lambda r: host(m.unpack(14, torch.from_numpy(piece("output", r, r + 8192).reshape(-1).copy()), 6656)), range(0, n, 8192))))); s.old = None
        if old: o = home.installed(str(old), "cpu", torch.bfloat16); strong = {x[2] for v in o.values() for x in v.values()}; assert len(strong) == 1; W["much"] = strong.pop(); s.old = {n: tuple(put(np.stack([host(o[l][gg][i]) for l in range(L)])) for i in (0, 1)) for gg, n in PLACES.items()}
        jax.block_until_ready((s.W, s.old)); s.loaded = time.time() - t0

    def used(s): m = s.chip.memory_stats() or {}; return {k: round(m[k] / 1e9, 2) for k in ("bytes_in_use", "peak_bytes_in_use", "bytes_limit") if k in m}


SIZES = sorted({1024, 1536, 2048, 2560, 3072, 3584, 4096, 5120, 6144, 8192, 12288, 16384} | {256, 512}); up_to = lambda n, L: next(x for x in L if x >= n)


def lay(texts, part):
    """Texts with their questions -> tables of one size. Also which spots are scored and how to cut the answer up again."""
    R = [len(t["ids"]) + sum(len(w) for _, w in t.get("probes", ())) for t in texts]; n = up_to(max(R), SIZES); b = up_to(len(texts), (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64)); part = min(part, n)
    ids, at, own, last = (np.zeros((b, n), np.int32) for _ in range(4)); own -= 1; spots, want, cut = [], [], []
    for k, t in enumerate(texts):
        m, a = len(t["ids"]), t["from"]; ids[k, :m], at[k, :m], last[k, :m], own[k, :m] = t["ids"], np.arange(m), np.arange(m), 0; i, w, c, p = list(range(a - 1, m - 1)), list(t["ids"][a:]), [m - a], m
        for g, (place, words) in enumerate(t.get("probes", ()), 1):
            e = p + len(words); ids[k, p:e], at[k, p:e], last[k, p:e], own[k, p:e] = words, place + 1 + np.arange(len(words)), place, g; i += [place] + list(range(p, e - 1)); w += words; c.append(len(words)); p = e
        spots += [k * n + j for j in i]; want += w; cut.append(c)
    size = up_to(len(spots), [2048 * j for j in range(1, 200)]); fill = lambda v: np.asarray(v + [0] * (size - len(v)), np.int32); return (ids, at, own, last, fill(spots), fill(want)), cut, len(spots), part


def step(net, add, texts, weigh, much=1., old=None, part=256):
    """As home.step: texts forwards, weigh(chances) -> weights, then back; slopes are added to the add-on of torch. weigh may also be the weights themselves: then nothing is read first (a quarter faster)."""
    t0 = time.time(); A, cut, n, part = lay(texts, part); L = net.shape.layers; assert much == 1.; put = functools.partial(jax.device_put, device=net.chip); A = tuple(map(put, A))
    new = {n_: tuple(put(np.stack([host(add[l][gg][i]) for l in range(L)])) for i in (0, 1)) for gg, n_ in PLACES.items()} if add else None
    if isinstance(weigh, list): said, got = None, np.zeros(len(A[-1]))
    else: got = np.asarray(reads(net.W, net.old, new, *A, part)); assert np.isfinite(got[:n]).all() and got[:n].max() < 1e-2; said, k = [], 0
    for c in cut if said is not None else ():
        v = []
        for m in c: v.append(torch.from_numpy(got[k:k + m].copy())); k += m
        said.append((v[0], v[1:]))
    t1 = time.time()
    if not weigh: return said, t1 - t0, 0.
    W = weigh if isinstance(weigh, list) else weigh(said); u, k = np.zeros(len(got), np.float32), 0
    for w, c in zip(W, cut): u[k:k + c[0]] = np.asarray(w, np.float32); k += sum(c)
    if not u.any(): return said, t1 - t0, 0.
    G = slopes(net.W, net.old, new, *A, put(u), part)
    for gg, n_ in PLACES.items():
        for i in (0, 1):
            g = torch.from_numpy(np.array(G[n_][i], np.float32)) / TIMES
            for l in range(L): p = add[l][gg][i]; p.grad = g[l].clone() if p.grad is None else p.grad + g[l]
    return said, t1 - t0, time.time() - t1
