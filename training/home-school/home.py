"""HOME SCHOOL: Muse learns on the laptop itself, layer by layer straight from its own 4-bit file (the very file that answers at home). No rented card, no engine.
One step: forwards through all layers, keeping only what goes INTO each; the loss; then from the last layer back to the first, each computed once more, handing its share of the blame down.
So never more than one layer is unpacked, and a few GB are enough. Only the add-on (LoRA) changes. The formulas are those of muse_cpu.py, which was checked against the real engine.
A text is {"ids": [...], "from": first word that is scored, "probes": [[place, [words]], ...]}; a probe is a short branch that sees the text up to its place (for "what would you answer now?")."""
import os, sys
LATE = "torch" in sys.modules and os.environ.get("UR_L0_SERIALIZE") != "2"      # the driver reads the setting while torch is loaded, never again: set before torch 0 of 20 results are stale, set after it 20 of 20 (31 December; this had spoiled test 53)
for k in ("UR_L0_SERIALIZE", "ZE_SERIALIZE"): os.environ.setdefault(k, "2")      # before the chip is touched: every command waits for the one before. Without it a small result that is read back at once can be stale (torch 2.16, driver 1.18, Arc 140T; found on 30 December by log chances of +22; no slower)
import functools, math, os, shutil, struct, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import torch
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint

FILE = Path.home() / ".lmstudio/models/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/Muse-Glimmer-1.5-30B-Uncensored-IQ4_XS.gguf"
MATRICES = ("attn_q", "attn_k", "attn_v", "attn_gate", "attn_output", "ffn_gate", "ffn_up", "ffn_down")
NORMS = ("attn_norm", "attn_q_norm", "attn_k_norm", "post_attention_norm", "ffn_norm", "post_ffw_norm")
CODES = [-127, -104, -83, -65, -49, -35, -22, -10, 1, 13, 25, 38, 53, 69, 89, 113]


class Shape:
    layers, wide, inner, heads, groups, head, near, words, times, soft, step = 52, 6656, 19968, 32, 2, 128, 2048, 202048, .19611613513818404, 20., 512
    style, eps, base, names = "muse-glimmer", 1e-5, 500000., MATRICES
    def __init__(s, **more): s.__dict__.update(more)


# ---------- the file
def contents(path, keys=False):
    """name -> (sizes, kind, place in the file, bytes); keys: also what the file says about itself"""
    one = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
    with open(path, "rb") as f:
        n = lambda c: struct.unpack("<" + c, f.read(struct.calcsize("<" + c)))[0]; text = lambda: f.read(n("Q"))
        def value(t):
            if t == 8: return text()
            if t != 9: return n(one[t])
            e, k = n("I"), n("Q"); return [text() for _ in range(k)] if e == 8 else f.seek(k * struct.calcsize(one[e]), 1) and None
        assert f.read(4) == b"GGUF"; n("I"); many, about = n("Q"), n("Q"); K = {text().decode(): value(n("I")) for _ in range(about)}; T = {}
        for _ in range(many): name = text().decode(); d = [n("Q") for _ in range(n("I"))]; T[name] = d, n("I"), n("Q")
        al = K.get("general.alignment", 32); base = (f.tell() + al - 1) // al * al; size = {0: (1, 4), 1: (1, 2), 8: (32, 34), 13: (256, 176), 14: (256, 210), 23: (256, 136)}
    T = {k: (d, t, base + at, math.prod(d) // size[t][0] * size[t][1]) for k, (d, t, at) in T.items()}; return (T, K) if keys else T


def pairs_of_codes(dev, kind):
    """One byte holds two 4-bit codes: a table of 256 pairs, each pair read as one 32-bit number."""
    t = torch.tensor(CODES, dtype=kind, device=dev); i = torch.arange(256, device=dev); return torch.stack([t[i & 15], t[i >> 4]], -1).contiguous().view(torch.int32).flatten()


def unpack4(b, rows, cols, table, kind):
    b = b.view(rows, cols // 256, 136); i = torch.arange(8, device=b.device)
    d = b[..., :2].contiguous().view(torch.float16).float(); high = b[..., 2].int() | b[..., 3].int() << 8
    s = d * ((b[..., 4:8].int()[..., i // 2] >> 4 * (i % 2) & 15 | (high[..., None] >> 2 * i & 3) << 4) - 32)
    w = table.index_select(0, b[..., 8:].reshape(-1).int()).view(kind).view(rows, -1, 8, 16, 2).transpose(-1, -2)      # 16 low halves, then 16 high halves
    return (w * s[..., None, None].to(kind)).reshape(rows, cols)


def unpack5(b, rows, cols, kind):
    b = b.view(rows, cols // 256, 176); f = lambda i: b[..., i:i + 2].contiguous().view(torch.float16).float(); x, y, z = b[..., 4:8], b[..., 8:12], b[..., 12:16]
    scale, low = f(0) * torch.cat([x & 63, z & 15 | (x >> 6) << 4], -1), f(2) * torch.cat([y & 63, z >> 4 | (y >> 6) << 4], -1); q = b[..., 48:].reshape(rows, -1, 4, 32)
    q = torch.stack([q & 15, q >> 4], -2).view(rows, -1, 8, 32) | (b[..., 16:48][..., None, :] >> torch.arange(8, device=b.device, dtype=torch.uint8)[:, None] & 1) << 4      # the fifth bit of part i is bit i
    return (q.float() * scale[..., None] - low[..., None]).to(kind).reshape(rows, cols)


def unpack6(b, rows, cols, kind):
    b = b.view(rows, cols // 256, 210); low, up = b[..., :128].reshape(rows, -1, 2, 2, 32).unbind(-2); two = b[..., 128:192].reshape(rows, -1, 2, 32)
    scale = b[..., 192:208].contiguous().view(torch.int8).view(rows, -1, 2, 8).float() * b[..., 208:210].contiguous().view(torch.float16).float()[..., None]
    q = torch.stack([low & 15 | (two & 3) << 4, up & 15 | (two >> 2 & 3) << 4, low >> 4 | (two >> 4 & 3) << 4, up >> 4 | (two >> 6) << 4], -2)
    return ((q.to(kind) - 32).view(rows, -1, 2, 8, 16) * scale[..., None].to(kind)).reshape(rows, cols)


class Muse:
    """The frozen numbers, one layer at a time. The next layer is fetched from the disk while this one is computed."""
    def __init__(s, path=FILE, dev="xpu", kind=torch.bfloat16):
        assert not (LATE and str(dev).startswith("xpu")), "import home before torch, otherwise the chip hands back old numbers"
        s.path, s.dev, s.kind, s.T, s.shape = path, dev, kind, contents(path), Shape(); s.pairs = pairs_of_codes(dev, kind); s.pool, s.next, s.f = ThreadPoolExecutor(1), {}, open(path, "rb", buffering=0); s.waited = 0.

    def fetch(s, at, size):
        b = bytearray(size); v, k = memoryview(b), 0; s.f.seek(at)
        while k < size: k += s.f.readinto(v[k:k + (1 << 26)]) or 1 / 0
        return torch.frombuffer(b, dtype=torch.uint8)

    def span(s, l): t = [v for k, v in s.T.items() if k.startswith(f"blk.{l}.")]; a = min(v[2] for v in t); return a, max(v[2] + v[3] for v in t) - a

    def layer(s, l, then=None):
        t = time.time(); job = s.next.pop(l, None); a = s.span(l)[0]; raw = (job.result() if job else s.pool.submit(s.fetch, *s.span(l)).result()); s.waited += time.time() - t; raw = raw.to(s.dev); s.next = {}
        if then is not None and 0 <= then < s.shape.layers: s.next[then] = s.pool.submit(s.fetch, *s.span(then))
        out = {}
        for n in NORMS + MATRICES:
            d, t, at, size = s.T[f"blk.{l}.{n}.weight"]; b = raw[at - a:at - a + size]
            out[n] = b.view(torch.float32) if t == 0 else torch.cat([s.unpack(t, c, d[0]) for c in b.split(size // d[1] * 4096)])
        return out

    def unpack(s, t, b, cols): rows = len(b) // (cols // 256 * {13: 176, 14: 210, 23: 136}[t]); return unpack4(b, rows, cols, s.pairs, s.kind) if t == 23 else (unpack5 if t == 13 else unpack6)(b, rows, cols, s.kind)

    def embed(s, ids):
        d, t, at, size = s.T["token_embd.weight"]; per = size // d[1]; u, where = torch.tensor(ids).unique(return_inverse=True)
        b = torch.cat([s.fetch(at + int(i) * per, per) for i in u]).to(s.dev); return norm(s.unpack(t, b, d[0])[where.to(s.dev)])

    def head(s):      # the word table: 2.7 GB while the loss is computed
        d, t, at, size = s.T["output.weight"]; per = size // d[1]; w = torch.empty(d[1], d[0], dtype=s.kind, device=s.dev)
        for r in range(0, d[1], 8192): n = min(8192, d[1] - r); w[r:r + n] = s.unpack(t, s.fetch(at + r * per, n * per).to(s.dev), d[0])
        n = s.T["output_norm.weight"]; return w, s.fetch(n[2], n[3]).view(torch.float32).to(s.dev)


class Small:
    """A small Qwen3 from its 8-bit file, all of it unpacked in memory: the test bench for new ways of teaching. The same doors as Muse."""
    def __init__(s, path, dev="xpu", kind=torch.bfloat16):
        assert not (LATE and str(dev).startswith("xpu")), "import home before torch, otherwise the chip hands back old numbers"
        s.dev, s.kind = dev, kind; s.T, K = contents(path, True); g = lambda k: K["qwen3." + k]; names = tuple(n for n in MATRICES if n != "attn_gate")
        s.shape = Shape(style="qwen3", layers=g("block_count"), wide=g("embedding_length"), inner=g("feed_forward_length"), heads=g("attention.head_count"), groups=g("attention.head_count_kv"), head=g("attention.key_length"), words=s.T["token_embd.weight"][0][1], soft=None, eps=g("attention.layer_norm_rms_epsilon"), base=g("rope.freq_base"), names=names)
        with open(path, "rb") as f: s.W = {n: s.read(f, *v) for n, v in s.T.items()}
        s.L = [{n: s.W[f"blk.{l}.{n}.weight"] for n in names + ("attn_norm", "attn_q_norm", "attn_k_norm", "ffn_norm")} for l in range(s.shape.layers)]
    def read(s, f, d, t, at, size):
        f.seek(at); b = torch.frombuffer(bytearray(f.read(size)), dtype=torch.uint8).to(s.dev)
        if t == 0: return b.view(torch.float32)
        if t == 1: return b.view(torch.float16).to(s.kind).reshape(d[1], d[0])
        assert t == 8, "only 8-bit and 16-bit files"; b = b.view(d[1], -1, 34); return (b[..., 2:].contiguous().view(torch.int8).float() * b[..., :2].contiguous().view(torch.float16).float()).to(s.kind).reshape(d[1], d[0])
    def layer(s, l, then=None): return s.L[l]
    def embed(s, ids): return s.W["token_embd.weight"][torch.tensor(ids, device=s.dev)]
    def head(s): return s.W.get("output.weight", s.W["token_embd.weight"]), s.W["output_norm.weight"]


PLACES = dict(attn_q="self_attn.q_proj", attn_k="self_attn.k_proj", attn_v="self_attn.v_proj", attn_output="self_attn.o_proj", ffn_gate="mlp.gate_proj", ffn_up="mlp.up_proj", ffn_down="mlp.down_proj", attn_norm="input_layernorm", ffn_norm="post_attention_layernorm", attn_q_norm="self_attn.q_norm", attn_k_norm="self_attn.k_norm")


class Folder(Small):
    """The same small Qwen3 from a folder as Hugging Face keeps it (for rented cards, where vLLM writes)."""
    def __init__(s, path, dev="cuda", kind=torch.bfloat16):
        import json; from safetensors.torch import load_file
        c = json.loads((Path(path) / "config.json").read_text("utf-8")); W = {k: v for f in sorted(Path(path).glob("*.safetensors")) for k, v in load_file(str(f)).items()}; s.dev, s.kind = dev, kind; names = tuple(n for n in MATRICES if n != "attn_gate"); base = c.get("rope_theta") or c["rope_parameters"]["rope_theta"]
        s.shape = Shape(style="qwen3", layers=c["num_hidden_layers"], wide=c["hidden_size"], inner=c["intermediate_size"], heads=c["num_attention_heads"], groups=c["num_key_value_heads"], head=c["head_dim"], words=c["vocab_size"], soft=None, eps=c["rms_norm_eps"], base=float(base), names=names)
        g = lambda k, norm=False: W[k].to(dev, torch.float32 if norm else kind); s.L = [{n: g(f"model.layers.{l}.{p}.weight", "norm" in n) for n, p in PLACES.items()} for l in range(s.shape.layers)]
        s.W = {"token_embd.weight": g("model.embed_tokens.weight"), "output_norm.weight": g("model.norm.weight", True)} | ({} if c.get("tie_word_embeddings") else {"output.weight": g("lm_head.weight")})


def melt_folder(path, new, add, much=1.):
    from safetensors.torch import load_file, save_file
    new = Path(new); new.mkdir(parents=True, exist_ok=True); [shutil.copyfile(f, new / f.name) for f in Path(path).iterdir() if f.is_file() and f.suffix in (".json", ".txt", ".jinja")]; (new / "model.safetensors.index.json").unlink(missing_ok=True); W = {k: v for f in sorted(Path(path).glob("*.safetensors")) for k, v in load_file(str(f)).items()}
    for l, v in add.items():
        for n, (A, B) in v.items(): k = f"model.layers.{l}.{PLACES[n]}.weight"; W[k] = W[k].float() + much * B.detach().float().cpu() @ A.detach().float().cpu()
    save_file({k: v.half().contiguous() for k, v in W.items()}, str(new / "model.safetensors"), metadata={"format": "pt"})      # 16-bit floats with 11 good digits: the 8 of bf16 would swallow part of the lesson


def melt(path, new, add, much=1.):
    """A copy of a 16-bit file with the add-on worked into its numbers: writes as fast as the untrained one."""
    T = contents(path); shutil.copyfile(path, new); c = lambda x: x.detach().float().cpu()
    with open(new, "r+b") as f:
        for l, v in add.items():
            for n, (A, B) in v.items(): d, t, at, size = T[f"blk.{l}.{n}.weight"]; assert t == 1, "only 16-bit files"; f.seek(at); w = torch.frombuffer(bytearray(f.read(size)), dtype=torch.float16).view(d[1], d[0]).float() + much * c(B) @ c(A); f.seek(at); f.write(w.half().numpy().tobytes())


# ---------- the formulas
def norm(x, w=None, eps=1e-5): y = x.float(); y = y * (y.pow(2).mean(-1, keepdim=True) + eps).rsqrt(); return (y if w is None else y * w).to(x.dtype)


def rope(x, at, base=500000., apart=False):      # x (words, heads, 128); apart: the two numbers of a turning pair lie half a head apart
    n = x.shape[-1]; a = at.float()[:, None] * base ** (-torch.arange(0, n, 2, device=x.device).float() / n); c, s = a.cos()[:, None], a.sin()[:, None]
    if apart: p, q = x.float().chunk(2, -1); return torch.cat([p * c - q * s, p * s + q * c], -1).to(x.dtype)
    p, q = x.float()[..., ::2], x.float()[..., 1::2]
    return torch.stack([p * c - q * s, p * s + q * c], -1).flatten(-2).to(x.dtype)


def attend(q, k, v, mask):      # (words, heads, 128), (seen words, groups, 128), who sees whom
    r = q.shape[1] // k.shape[1]; f = lambda x: x.transpose(0, 1)[None]
    return F.scaled_dot_product_attention(f(q), f(k).repeat_interleave(r, 1), f(v).repeat_interleave(r, 1), attn_mask=mask[None, None]).squeeze(0).transpose(0, 1).flatten(1)


@functools.lru_cache(64)
def sight(far, near, piece, n, probes, dev):
    """Which words see which, in pieces: (rows, columns, mask). First the text itself, then all probes at once: each sees the text up to its place and its own words. Kept, because every layer asks again."""
    out = []
    for a in range(0, n, piece):
        b = min(n, a + piece); lo = 0 if far else max(0, a - near + 1); i, j = torch.arange(a, b)[:, None], torch.arange(lo, b); out.append((slice(a, b), slice(lo, b), ((j <= i) & (far | (i - j < near))).to(dev)))
    if probes:
        own, place, i = (torch.cat(v) for v in zip(*[(torch.full((m,), k), torch.full((m,), p), torch.arange(m)) for k, (p, m) in enumerate(probes)])); j, m = torch.arange(n), len(i); at = (place + 1 + i)[:, None]
        text, mine = (j <= place[:, None]) & (far | (at - j < near)), (own[:, None] == own) & (i <= i[:, None]) & (far | (i[:, None] - i < near)); out.append((slice(n, n + m), slice(0, n + m), torch.cat([text, mine], 1).to(dev)))
    return out


def looks(s, l, n, probes, dev="cpu"): return sight(s.style != "muse-glimmer" or l % 4 == 3, s.near, s.step, n, tuple(map(tuple, probes)), dev)


def even(t, words=64, rows=128):
    """The text filled up behind its end, so that only a few different sizes occur: the chip builds its programs anew for every size, which took nine tenths of the time with a small model. Nothing that is scored sees the filling."""
    ids = t["ids"] + [0] * (-len(t["ids"]) % words); P = list(t.get("probes", ())); more = -(len(ids) + sum(len(w) for _, w in P)) % rows; return dict(ids=ids, probes=P + [[0, [0] * more]] * (more > 0))


def places(n, probes, dev): return torch.cat([torch.arange(n)] + [p + 1 + torch.arange(m) for p, m in probes]).to(dev)


def block(s, l, x, W, add, much, n, probes, old=None):      # x (words, wide): one text of n words with its probes behind it. add: name -> (A, B), learns; old: name -> (A, B, strength), an add-on that is already there and stays as it is
    def go(name, v):
        y = F.linear(v, W[name])
        for A, B, m in ([(*add[name], much)] if name in add else []) + ([old[name]] if old and name in old else []): y = y + F.linear(F.linear(v, A.to(v.dtype)), B.to(v.dtype)) * m
        return y
    t, at = len(x), places(n, probes, x.device); z = norm(x, W["attn_norm"], s.eps); q = norm(go("attn_q", z).view(t, s.heads, s.head), W["attn_q_norm"], s.eps); k = norm(go("attn_k", z).view(t, s.groups, s.head), W["attn_k_norm"], s.eps); qwen = s.style == "qwen3"; v = go("attn_v", z).view(t, s.groups, s.head)
    if qwen: q, k = rope(q, at, s.base, True), rope(k, at, s.base, True)
    elif l % 4 != 3: q, k = rope(q, at), rope(k, at)
    out = []
    for rows, cols, mask in looks(s, l, n, probes, x.device): a = q[rows], k[cols], v[cols], mask; out.append(checkpoint(attend, *a, use_reentrant=False) if torch.is_grad_enabled() else attend(*a))
    if qwen: x = x + go("attn_output", torch.cat(out)); z = norm(x, W["ffn_norm"], s.eps); return x + go("ffn_down", F.silu(go("ffn_gate", z)) * go("ffn_up", z))
    x = x + norm(go("attn_output", torch.cat(out) * torch.sigmoid(go("attn_gate", z))), W["post_attention_norm"], 1e-8); del q, k, v, out
    z = norm(x, W["ffn_norm"]); return x + norm(go("ffn_down", F.silu(go("ffn_gate", z)) * go("ffn_up", z)), W["post_ffw_norm"], 1e-8)


def fresh_add_on(s, r, dev, seed=1, layers=None):
    """A starts small and random, B at zero: at first the add-on does nothing."""
    g = torch.Generator().manual_seed(seed); q, k = s.heads * s.head, s.groups * s.head; size = dict(attn_q=(s.wide, q), attn_k=(s.wide, k), attn_v=(s.wide, k), attn_gate=(s.wide, q), attn_output=(q, s.wide), ffn_gate=(s.wide, s.inner), ffn_up=(s.wide, s.inner), ffn_down=(s.inner, s.wide))
    return {l: {n: [((torch.rand(r, a, generator=g) * 2 - 1) / math.sqrt(a)).to(dev).requires_grad_(), torch.zeros(b, r, device=dev, requires_grad=True)] for n, (a, b) in size.items() if n in s.names} for l in (range(s.layers) if layers is None else layers)}


def installed(path, dev, kind):
    """An add-on file of the engine -> {layer: {name: (A, B, strength)}}"""
    T, K = contents(path, True); read = lambda n: torch.frombuffer(bytearray(f.read(n[3])) if f.seek(n[2]) or 1 else b"", dtype=torch.float16).view(n[0][1], n[0][0]).to(dev, kind); out = {}
    with open(path, "rb") as f:
        for n in T:
            if n.endswith(".lora_a"): _, l, name, *_ = n.split("."); A, B = read(T[n]), read(T[n[:-1] + "b"]); out.setdefault(int(l), {})[name] = A, B, K["adapter.lora.alpha"] / A.shape[0]
    return out


def step(net, add, texts, weigh, much=1., old={}):
    """texts forwards; weigh(chances) -> weights per scored word, or None for reading only; then back. chances: per text the log chance of every scored word, and of every probe's words.
    weigh returns per text a list of numbers w: the loss is -sum(w * log chance); a text with nothing but zeros is not carried back. Gradients are added to the add-on. Returns (chances, seconds forwards, seconds back)."""
    s, dev = net.shape, net.dev; t0 = time.time(); lowest = min(add) if add else s.layers; E = [even(x) for x in texts]; P = [[(p, len(w)) for p, w in x["probes"]] for x in E]
    X = [net.embed(x["ids"] + [i for _, w in x["probes"] for i in w]) for x in E]; saved = {}
    with torch.no_grad():
        for l in range(s.layers):
            if weigh and l >= lowest: saved[l] = X
            W = net.layer(l, l + 1); X = [block(s, l, x, W, add.get(l, {}), much, len(t["ids"]), p, old.get(l)) for x, t, p in zip(X, E, P)]; del W
    table, last = net.head(); spots, want, cut = [], [], []
    for t, e in zip(texts, E):
        n, a = len(t["ids"]), t["from"]; i, w, c, at = list(range(a - 1, n - 1)), list(t["ids"][a:]), [n - a], len(e["ids"])
        for place, words in t.get("probes", ()): i += [place] + list(range(at, at + len(words) - 1)); w += words; c.append(len(words)); at += len(words)
        spots.append(torch.tensor(i, device=dev)); want.append(torch.tensor(w, device=dev)); cut.append(c)

    def chance(h, w): y = F.linear(norm(F.pad(h, (0, 0, 0, 256 - len(w))), last, s.eps).to(table.dtype), table)[:len(w)].float(); y = s.soft * torch.tanh(y * (s.times / s.soft)) if s.soft else y; return torch.log_softmax(y, -1).gather(1, w[:, None])[:, 0]
    with torch.no_grad(): said = [torch.cat([chance(x[i], v) for i, v in zip(at.split(256), w.split(256))]) for x, at, w in zip(X, spots, want)]
    if "xpu" in str(dev): torch.xpu.synchronize()
    said = [v.cpu().split(c) for v, c in zip(said, cut)]; top = max(float(v.max()) for c in said for v in c if len(v)); assert top < 1e-2, f"the chip gave a chance above 1 (log {top:.2f})"
    said = [(c[0], list(c[1:])) for c in said]; t1 = time.time()
    if not weigh: return said, t1 - t0, 0.
    G, M = [], [torch.as_tensor(m, dtype=torch.float32) for m in weigh(said)]; go = [bool(m.any()) for m in M]
    for x, at, w, m in zip(X, spots, want, M):
        g = torch.zeros_like(x, dtype=torch.float32); m = m.to(dev)
        for i, v, u in zip(at[:len(m)].split(256), w[:len(m)].split(256), m.split(256)):
            if u.any(): h = x[i].float().requires_grad_(); (-(chance(h, v) * u).sum()).backward(); g.index_add_(0, i, h.grad)
        G.append(g.to(net.kind))
    del table, X
    for l in reversed(range(lowest, s.layers)) if any(go) else ():
        W = net.layer(l, l - 1 if l > lowest else None)
        for k, (t, p) in enumerate(zip(E, P)):
            if not go[k]: continue
            x = saved[l][k].detach().requires_grad_(l > lowest); y = block(s, l, x, W, add.get(l, {}), much, len(t["ids"]), p, old.get(l)); y.backward(G[k]); G[k] = x.grad; del y, x
        del W, saved[l]
    return said, t1 - t0, time.time() - t1
