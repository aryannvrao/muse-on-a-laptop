"""Muse on two processor threads, layer by layer straight from the file, own code (no engine). For small experiments only.
A batch is a set of token sequences; common beginnings are computed once (a tree). Work is cut into runs of < 3 minutes with saved states.
Checked against the recorded scores of the real engine, see check()."""
import os, sys, json, time, glob, re, pickle, ctypes, functools
for k in ("OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS", "OMP_NUM_THREADS"): os.environ[k] = "2"
import numpy as np, numba as nb
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
S = "SCRATCH"
TMP = "SCRATCH/cpu"
FILE = glob.glob(os.path.expanduser("~/.lmstudio/models/AtomicChat/*/Muse-Glimmer-1.5-30B-Uncensored-IQ4_XS.gguf"))[0]
L, D, FF, H, KV, HD = 52, 6656, 19968, 32, 2, 128

def table():
    p = TMP + "/tensors.pkl"
    if not os.path.exists(p):
        sys.path.insert(0, S + "/src/llama.cpp-b13614/gguf-py"); from gguf import GGUFReader
        r = GGUFReader(FILE); T = {t.name: (t.tensor_type.name, [int(x) for x in t.shape], int(t.data_offset), int(t.n_bytes)) for t in r.tensors}
        f = r.fields; toks = [bytes(f["tokenizer.ggml.tokens"].parts[i]).decode("utf-8") for i in f["tokenizer.ggml.tokens"].data]
        merges = [bytes(f["tokenizer.ggml.merges"].parts[i]).decode("utf-8") for i in f["tokenizer.ggml.merges"].data]
        types = [int(f["tokenizer.ggml.token_type"].parts[i][0]) for i in f["tokenizer.ggml.token_type"].data]
        pickle.dump((T, toks, merges, types), open(p, "wb"))
    return pickle.load(open(p, "rb"))
T, TOKS, MERGES, TYPES = table()

# ---------- words <-> numbers (byte-level BPE, "llama4" cutting rule for ASCII and Latin letters)
def b2u():
    bs = list(range(33, 127)) + list(range(161, 173)) + list(range(174, 256)); cs = bs[:]; n = 0
    for b in range(256):
        if b not in bs: bs.append(b); cs.append(256 + n); n += 1
    return dict(zip(bs, map(chr, cs)))
B2U = b2u(); U2B = {v: k for k, v in B2U.items()}
ID = {t: i for i, t in enumerate(TOKS)}; RANK = {m: i for i, m in enumerate(MERGES)}
SPECIAL = sorted((t for t, y in zip(TOKS, TYPES) if y in (3, 4) and t.startswith("<|")), key=len, reverse=True)
UP, LO = "A-ZÀ-ÖØ-Þ", "a-zß-öø-ÿ"; LT = UP + LO; AP = r"(?:'(?:[sStTmMdD]|[rR][eE]|[vV][eE]|[lL][lL]))?"
CUT = re.compile(rf"[^\r\n{LT}0-9]?[{UP}]*[{LO}]+{AP}|[^\r\n{LT}0-9]?[{UP}]+[{LO}]*{AP}|[0-9]{{1,3}}| ?[^\s{LT}0-9]+[\r\n/]*|\s*[\r\n]+|\s+(?!\S)|\s+")
@functools.lru_cache(200000)
def bpe(w):
    p = [B2U[b] for b in w.encode("utf-8")]
    while len(p) > 1:
        r = [(RANK.get(a + " " + b, 1 << 30), i) for i, (a, b) in enumerate(zip(p, p[1:]))]; m, i = min(r)
        if m == 1 << 30: break
        p[i:i + 2] = [p[i] + p[i + 1]]
    return tuple(ID[x] for x in p)
SPLIT = re.compile("(" + "|".join(map(re.escape, SPECIAL)) + ")")
def encode(text):
    out = []
    for part in SPLIT.split(text):
        if part in ID and part.startswith("<|"): out.append(ID[part])
        else:
            for w in CUT.findall(part): out += bpe(w)
    return out
def word(i):
    t = TOKS[i]
    try: return bytes(U2B[c] for c in t).decode("utf-8", "replace")
    except KeyError: return t

# ---------- weights
HALF = np.arange(65536, dtype=np.uint16).view(np.float16).astype(np.float32)
KQ = np.array([-127, -104, -83, -65, -49, -35, -22, -10, 1, 13, 25, 38, 53, 69, 89, 113], np.float32)
@nb.njit(parallel=True, fastmath=True, cache=True)
def deq4(raw, nrow, nb_row, b0, b1, out, HALF, KQ):
    for r in nb.prange(nrow):
        for b in range(b0, b1):
            p = (r * nb_row + b) * 136; d = HALF[raw[p] | (np.uint32(raw[p + 1]) << 8)]; h = np.uint32(raw[p + 2]) | (np.uint32(raw[p + 3]) << 8)
            for ib in range(8):
                ls = ((raw[p + 4 + ib // 2] >> (4 * (ib % 2))) & 15) | ((h & 3) << 4); h >>= 2; dl = d * (np.float32(ls) - 32); o = (b - b0) * 256 + ib * 32; s = p + 8 + ib * 16
                for j in range(16):
                    q = raw[s + j]; out[r, o + j] = dl * KQ[q & 15]; out[r, o + j + 16] = dl * KQ[q >> 4]
@nb.njit(parallel=True, fastmath=True, cache=True)
def deq6(raw, nrow, nb_row, out, HALF):
    for r in nb.prange(nrow):
        for b in range(nb_row):
            p = (r * nb_row + b) * 210; d = HALF[raw[p + 208] | (np.uint32(raw[p + 209]) << 8)]; o = b * 256
            for half in range(2):
                ql = p + half * 64; qh = p + 128 + half * 32; sc = p + 192 + half * 8; y = o + half * 128
                for l in range(32):
                    g = raw[qh + l]; a = raw[ql + l]; c = raw[ql + l + 32]; m = l // 16
                    out[r, y + l] = d * np.int8(raw[sc + m]) * (np.float32((a & 15) | ((g & 3) << 4)) - 32)
                    out[r, y + l + 32] = d * np.int8(raw[sc + 2 + m]) * (np.float32((c & 15) | (((g >> 2) & 3) << 4)) - 32)
                    out[r, y + l + 64] = d * np.int8(raw[sc + 4 + m]) * (np.float32((a >> 4) | (((g >> 4) & 3) << 4)) - 32)
                    out[r, y + l + 96] = d * np.int8(raw[sc + 6 + m]) * (np.float32((c >> 4) | ((g >> 6) << 4)) - 32)
FH = open(FILE, "rb", buffering=0)
def raw(name, r0=0, r1=None):
    ty, sh, off, nby = T[name]
    if ty == "F32": FH.seek(off); return np.frombuffer(FH.read(nby), np.float32)
    rows = sh[1]; r1 = rows if r1 is None else r1; per = nby // rows; FH.seek(off + r0 * per); return np.frombuffer(FH.read((r1 - r0) * per), np.uint8)
def rowsof(name, r0, r1, buf=None):
    C = T[name][1][0]; out = np.empty((r1 - r0, C), np.float32) if buf is None else buf[:r1 - r0]
    x = raw(name, r0, r1)
    if T[name][0] == "IQ4_XS": deq4(x, r1 - r0, C // 256, 0, C // 256, out, HALF, KQ)
    elif T[name][0] == "Q6_K": deq6(x, r1 - r0, C // 256, out, HALF)
    else:
        sys.path.insert(0, S + "/src/llama.cpp-b13614/gguf-py"); from gguf import quants, GGMLQuantizationType as G
        out[:] = quants.dequantize(x.reshape(r1 - r0, -1), G[T[name][0]])
    return out
def times(name, X, step=1024):   # W @ X, X is (inputs, tokens)
    R = T[name][1][1]; Y = np.empty((R, X.shape[1]), np.float32); buf = np.empty((step, X.shape[0]), np.float32)
    for r in range(0, R, step): e = min(R, r + step); np.matmul(rowsof(name, r, e, buf), X, out=Y[r:e])
    return Y
FAST = None
if os.path.exists(TMP + "/muse_fast.dll") and not os.environ.get("SLOW"):
    FAST = ctypes.CDLL(TMP + "/muse_fast.dll"); fp = np.ctypeslib.ndpointer(np.float32, flags="C"); up = np.ctypeslib.ndpointer(np.uint8, flags="C"); I = ctypes.c_int
    FAST.mul4.argtypes = [up, I, I, fp, I, fp]; FAST.ffn4.argtypes = [up, up, up, I, I, fp, I, fp]; FAST.mul4.restype = FAST.ffn4.restype = None
def times(name, X, step=1024, part=2048, slow=times):   # whole-number routine for the 4-bit format, X (inputs, tokens)
    if not FAST or T[name][0] != "IQ4_XS": return slow(name, X, step)
    C, R = T[name][1][:2]; N = X.shape[1]; Y = np.empty((R, N), np.float32); w = raw(name)
    for a in range(0, N, part): x = np.ascontiguousarray(X[:, a:a + part].T); y = np.empty((len(x), R), np.float32); FAST.mul4(w, R, C, x, len(x), y); Y[:, a:a + part] = y.T
    return Y
def ffn(p, Z, part=2048):
    N = Z.shape[1]; Y = np.empty((D, N), np.float32); w = [raw(p + n + ".weight") for n in ("ffn_gate", "ffn_up", "ffn_down")]
    for a in range(0, N, part): x = np.ascontiguousarray(Z[:, a:a + part].T); y = np.empty_like(x); FAST.ffn4(*w, D, FF, x, len(x), y); Y[:, a:a + part] = y.T
    return Y
def norm(X, w=None, eps=1e-5):   # X is (channels, tokens)
    Y = X / np.sqrt(np.mean(X * X, 0) + eps); return Y if w is None else Y * w[:, None]

# ---------- a set of sequences as a tree
class Tree:
    def __init__(s, seqs):   # seqs: {name: (group, [tokens])}; words see only their own ancestors
        s.tok, s.par, s.pos, s.grp, s.path = [], [], [], [], {}; kids = {}
        for name, (g, ids) in seqs.items():
            at, path = -1, []
            for d, t in enumerate(ids):
                k = (at, t)
                if k not in kids: kids[k] = len(s.tok); s.tok.append(t); s.par.append(at); s.pos.append(d); s.grp.append(g)
                elif s.grp[kids[k]] != g: s.grp[kids[k]] = -1      # shared by several groups
                at = kids[k]; path.append(at)
            s.path[name] = np.array(path)
        s.tok, s.par, s.pos, s.grp = map(np.array, (s.tok, s.par, s.pos, s.grp)); n = len(s.tok); s.blocks = []; s.tok %= 1000000   # word + 1000000 = the same word on a branch of its own
        common = np.flatnonzero(s.grp == -1); s.blocks.append((common, common))
        for g in sorted(set(s.grp) - {-1}): own = np.flatnonzero(s.grp == g); s.blocks.append((own, np.concatenate([common, own])))
        anc = [None] * n
        for i in range(n): anc[i] = (anc[s.par[i]] if s.par[i] >= 0 else []) + [i]
        s.mask = []
        for own, see in s.blocks:
            at = {j: c for c, j in enumerate(see)}; M = np.zeros((len(own), len(see)), bool)
            for r, i in enumerate(own): M[r, [at[j] for j in anc[i] if j in at]] = True
            s.mask.append(M)
    def cut(s, who, whom):   # words `who` no longer see the words `whom` (both lists of nodes)
        who, whom = set(map(int, who)), set(map(int, whom))
        for (own, see), M in zip(s.blocks, s.mask):
            r = [i for i, j in enumerate(own) if int(j) in who]; c = [i for i, j in enumerate(see) if int(j) in whom]
            if r and c: M[np.ix_(r, c)] = False
def rope(x, pos):   # x (tokens, heads, 128)
    th = pos[:, None] * (500000.0 ** (-np.arange(0, HD, 2) / HD))[None]; c, n = np.cos(th)[:, None].astype(np.float32), np.sin(th)[:, None].astype(np.float32); a, b = x[..., 0::2], x[..., 1::2]
    y = np.empty_like(x); y[..., 0::2] = a * c - b * n; y[..., 1::2] = a * n + b * c; return y
def layer(l, X, tr, rec, hook=None):   # X (channels, tokens)
    p = f"blk.{l}."; N = X.shape[1]; Z = norm(X, raw(p + "attn_norm.weight"))
    q = times(p + "attn_q.weight", Z).T.reshape(N, H, HD); k = times(p + "attn_k.weight", Z).T.reshape(N, KV, HD); v = times(p + "attn_v.weight", Z).T.reshape(N, KV, HD)
    q = q / np.sqrt(np.mean(q * q, -1, keepdims=True) + 1e-5) * raw(p + "attn_q_norm.weight"); k = k / np.sqrt(np.mean(k * k, -1, keepdims=True) + 1e-5) * raw(p + "attn_k_norm.weight")
    if l % 4 != 3: q, k = rope(q, tr.pos), rope(k, tr.pos)
    O = np.zeros((N, H, HD), np.float32)
    for (own, see), M in zip(tr.blocks, tr.mask):
        if not len(own): continue
        for g in range(KV):
            a = (q[own, g * 16:(g + 1) * 16].reshape(-1, HD) @ k[see, g].T).reshape(len(own), 16, len(see)) / HD ** .5
            np.putmask(a, ~np.broadcast_to(M[:, None], a.shape), -1e30); a -= a.max(-1, keepdims=True); np.exp(a, out=a); a /= a.sum(-1, keepdims=True)
            O[own, g * 16:(g + 1) * 16] = (a.reshape(-1, len(see)) @ v[see, g]).reshape(len(own), 16, HD)
    G = times(p + "attn_gate.weight", Z); G = 1 / (1 + np.exp(-G)); A = times(p + "attn_output.weight", O.reshape(N, -1).T * G)
    rec["gate"][l] = G.mean(0); rec["la"][l] = np.sqrt(np.mean(A * A, 0)); del G, O, q, k, v, Z
    A = norm(A, raw(p + "post_attention_norm.weight"), 1e-8)
    if hook: A = hook(l, 0, A, rec["la"][l])
    X = X + A; Z = norm(X, raw(p + "ffn_norm.weight")); Y = np.zeros((D, N), np.float32); st = 1024; B1 = np.empty((st, D), np.float32); B2 = np.empty((D, st), np.float32)
    down = raw(p + "ffn_down.weight")
    if FAST: Y = ffn(p, Z)
    for u in range(0, 0 if FAST else FF, st):
        e = min(FF, u + st); hg = rowsof(p + "ffn_gate.weight", u, e, B1) @ Z; hu = rowsof(p + "ffn_up.weight", u, e, B1) @ Z
        hg /= (1 + np.exp(-hg)); hg *= hu; W = B2[:, :e - u]
        if e - u != st: W = np.empty((D, e - u), np.float32)
        deq4(down, D, FF // 256, u // 256, e // 256, W, HALF, KQ); Y += W @ hg
    rec["lf"][l] = np.sqrt(np.mean(Y * Y, 0)); Y = norm(Y, raw(p + "post_ffw_norm.weight"), 1e-8)
    if hook: Y = hook(l, 1, Y, rec["lf"][l])
    return X + Y
def head(X, want, k=8, step=4096):
    """log chances: X (channels, tokens), want = list of token arrays to look up per position; returns top-k ids, their log chances and the wanted ones"""
    X = norm(X, raw("output_norm.weight")); N = X.shape[1]; R = 202048; buf = np.empty((step, D), np.float32); tot = np.zeros(N); ti = np.zeros((N, k), np.int64); tv = np.full((N, k), -1e9); W = [np.zeros(len(w)) for w in want]
    for r in range(0, R, step):
        e = min(R, r + step); y = rowsof("output.weight", r, e, buf) @ X; y = 20 * np.tanh(y * (0.1961161345243454 / 20)); tot += np.exp(y.astype(np.float64)).sum(0)
        p = np.argpartition(-y, k, 0)[:k]; v = np.concatenate([tv, np.take_along_axis(y, p, 0).T], 1); i = np.concatenate([ti, p.T + r], 1); o = np.argsort(-v, 1)[:, :k]; tv, ti = np.take_along_axis(v, o, 1), np.take_along_axis(i, o, 1)
        for n, w in enumerate(want):
            for j, t in enumerate(w):
                if r <= t < e: W[n][j] = y[t - r, n]
    lt = np.log(tot); return ti, tv - lt[:, None], [w - lt[n] for n, w in enumerate(W)]
def embed(tok):
    ty, sh, off, nby = T["token_embd.weight"]; per = nby // sh[1]; X = np.empty((len(tok), D), np.float32); u, inv = np.unique(tok, return_inverse=True); E = np.empty((len(u), D), np.float32)
    for n, t in enumerate(u): FH.seek(off + int(t) * per); deq4(np.frombuffer(FH.read(per), np.uint8), 1, D // 256, 0, D // 256, E[n:n + 1], HALF, KQ)
    return norm(E[inv].T)
class Power(ctypes.Structure): _fields_ = [("line", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("percent", ctypes.c_ubyte), ("saver", ctypes.c_ubyte), ("left", ctypes.c_ulong), ("full", ctypes.c_ulong)]
def mains():     # rule of the lab: no heavy work on battery at or below 45%; waits until the charger is back
    p = Power()
    while ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p)) and p.line == 0 and p.percent <= 45: time.sleep(20)
def run(job, tr, limit=150, hook=None, last=L, keep=()):
    """continue a job; returns the state after the last layer, or None if the time for this run is over (call again)"""
    t0 = time.time(); f = f"{TMP}/{job}.npz"
    if os.path.exists(f): z = np.load(f); X, l0, rec = z["X"], int(z["l"]), {k: z[k] for k in ("gate", "la", "lf")}
    else: X, l0, rec = embed(tr.tok), 0, {k: np.zeros((L, len(tr.tok)), np.float32) for k in ("gate", "la", "lf")}
    for l in range(l0, last):
        mains(); X = layer(l, X, tr, rec, hook)
        if l in keep: np.save(f"{TMP}/{job}-{l}.npy", X)
        if l == last - 1 or time.time() - t0 > limit:
            np.savez(f, X=X, l=l + 1, **rec); print(f"{job}: layer {l} done, {time.time() - t0:.0f} s, {len(tr.tok)} words", flush=True)
            if l < last - 1: return None
    return X, rec
