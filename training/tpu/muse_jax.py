"""Muse Glimmer 1.5 30B (text part) in JAX: forward pass, add-on on the same 416 places as today's training, one training step, the same add-on file format.
Written after config.json and transformers 5.15.0 (modeling_muse_glimmer.py). Nothing here knows about Kaggle or Colab; chips and memory are read, not assumed.
Weights keep PyTorch's layout (out, in), so y = x @ W.T. All blocks run in ONE loop; the two kinds of block differ only in two numbers: positions on or off, and how far the block sees."""
import concurrent.futures as cf, functools, json, math, struct, time, urllib.request
from pathlib import Path
import numpy as np
import jax, jax.numpy as jnp
from jax import lax
from jax.sharding import NamedSharding, PartitionSpec as P

REPO, VERSION = "unsloth/Muse-Glimmer-1.5-30B", "a3695f989bc94d62ae63c59293f28e53c0a186de"      # stock weights, the same as in today's notebooks
HEAD = "model.language_model."
LAYERS = dict(q="self_attn.q_proj", k="self_attn.k_proj", v="self_attn.v_proj", o="self_attn.o_proj", see="self_attn.gate_proj", gate="mlp.gate_proj", up="mlp.up_proj", down="mlp.down_proj")      # the 8 places of an add-on in a block
NORMS = dict(n1="input_layernorm", n2="post_attention_layernorm", n3="pre_feedforward_layernorm", n4="post_feedforward_layernorm")


# ---- settings of the model ----
def settings(config, blocks=None):
    """config: the published config.json. blocks: only these blocks, for tests"""
    c = config.get("text_config", config); blocks = list(range(c["num_hidden_layers"])) if blocks is None else blocks
    assert c["hidden_activation"] == "silu" and not c["attention_bias"] and not c["tie_word_embeddings"] and c["rope_parameters"]["rope_type"] == "default"
    return dict(blocks=blocks, width=c["hidden_size"], heads=c["num_attention_heads"], groups=c["num_key_value_heads"], head=c["head_dim"], inner=c["intermediate_size"], words=c["vocab_size"], eps=c["rms_norm_eps"], eps_after=c["post_norm_eps"], sharp=c["qk_scale_factor"],
                base=c["rope_parameters"]["rope_theta"], turn=[bool(c["layer_rope_theta"][i]) for i in blocks], view=[c["sliding_window"] if c["layer_types"][i] == "sliding_attention" else 1 << 30 for i in blocks], times=c["output_multiplier"], cap=c["final_logit_softcapping"])


def sizes(c):
    """name: (out, in) of the 8 large matrices of a block"""
    q, kv = c["heads"] * c["head"], c["groups"] * c["head"]; d, f = c["width"], c["inner"]
    return dict(q=(q, d), k=(kv, d), v=(kv, d), o=(d, q), see=(q, d), gate=(f, d), up=(f, d), down=(d, f))


# ---- the model ----
again = functools.partial(jax.checkpoint, prevent_cse=False)      # work out again on the way back instead of keeping; the protection is not needed inside a loop (JAX's own advice)
def rms(x, eps): y = x.astype(jnp.float32); return y * lax.rsqrt(jnp.mean(y * y, -1, keepdims=True) + eps)
def centred(x, w, eps): return (rms(x, eps) * (1 + w.astype(jnp.float32))).astype(x.dtype)
def turned(x, cos, sin): a, b = jnp.split(x, 2, -1); return x * cos + jnp.concatenate([-b, a], -1) * sin


def attend(q, k, v, view, part):
    """q (texts, words, groups, heads of a group, 128), k and v (texts, words, groups, 128). The table of who looks at whom is made for `part` words at a time, it would be the largest thing in memory"""
    n = q.shape[1]; assert n % part == 0, (n, part); at = jnp.arange(n)

    @again
    def some(first):
        s = jnp.einsum("bsgnh,btgh->bgnst", lax.dynamic_slice_in_dim(q, first, part, 1), k).astype(jnp.float32) * q.shape[-1] ** -0.5; far = (first + jnp.arange(part))[:, None] - at[None]
        return jnp.einsum("bgnst,btgh->bsgnh", jax.nn.softmax(jnp.where((far >= 0) & (far < view), s, -1e30), -1).astype(v.dtype), v)
    y = jnp.moveaxis(lax.map(some, jnp.arange(0, n, part)), 0, 1); return y.reshape(q.shape)


def block(x, w, add, turn, view, cos, sin, c, scale, part):
    """One block. add: {place: (A (rank, in), B (out, rank))} or None"""
    def times(name, y):
        z = y @ w[name].T
        if add is None: return z
        a, b = (t.astype(y.dtype) for t in add[name]); return z + (y @ a.T) @ b.T * jnp.asarray(scale, y.dtype)
    b, n, _ = x.shape; g, m, h = c["groups"], c["heads"] // c["groups"], c["head"]; y = centred(x, w["n1"], c["eps"]); cos, sin = jnp.where(turn, cos, 1.0), jnp.where(turn, sin, 0.0)
    q = rms(times("q", y).reshape(b, n, g, m, h), c["eps"]) * c["sharp"]; k = rms(times("k", y).reshape(b, n, g, h), c["eps"]); v = times("v", y).reshape(b, n, g, h)
    q = turned(q, cos[None, :, None, None], sin[None, :, None, None]).astype(x.dtype); k = turned(k, cos[None, :, None], sin[None, :, None]).astype(x.dtype)
    z = attend(q, k, v, view, part).reshape(b, n, -1) * jax.nn.sigmoid(times("see", y)); x = x + centred(times("o", z), w["n2"], c["eps_after"])
    y = centred(x, w["n3"], c["eps"]); return x + centred(times("down", jax.nn.silu(times("gate", y)) * times("up", y)), w["n4"], c["eps_after"])


def run_blocks(W, add, words, c, scale=1.0, part=256, put=None, keep=False):
    """-> the state after the last block, before the last norm (keep: also after every block). put: see place()"""
    put = put or (lambda kind, t: t); dtype = W["blocks"]["q"].dtype; n = words.shape[1]
    x = put("texts", rms(put("texts", jnp.take(W["words"], words, 0)), c["eps"]).astype(dtype))
    f = jnp.arange(n, dtype=jnp.float32)[:, None] * jnp.asarray(1.0 / c["base"] ** (np.arange(0, c["head"], 2) / c["head"]), jnp.float32)[None]; f = jnp.concatenate([f, f], -1); cos, sin = jnp.cos(f), jnp.sin(f)

    @again      # only the input of a block is kept for the way back
    def one(x, l):
        i, add_i, turn, view = l      # the weights are picked by number and not handed in, so that no second copy of them is kept for the way back
        w = {k: put("whole", lax.dynamic_index_in_dim(t, i, keepdims=False)) for k, t in W["blocks"].items()}; add_i = add_i and {k: tuple(put("whole", t) for t in ab) for k, ab in add_i.items()}
        x = put("texts", block(x, w, add_i, turn, view, cos, sin, c, scale, part)); return x, (x if keep else None)
    L = len(c["blocks"]); return lax.scan(one, x, (jnp.arange(L), add, jnp.asarray(c["turn"]), jnp.asarray(c["view"], jnp.int32)))


def scores(W, x, c):
    y = (rms(x, c["eps"]) * W["norm"].astype(jnp.float32)).astype(x.dtype) @ W["out"].T; return c["cap"] * jnp.tanh(y.astype(jnp.float32) * c["times"] / c["cap"])


def loss(add, W, words, weight, c, scale=1.0, part=256, put=None):
    """Mean surprise at the next word, over the words with weight. words (texts, n + 1), weight (texts, n). The scores (202,048 per word) are made for a slice of words at a time"""
    put_ = put or (lambda kind, t: t); x, _ = run_blocks(W, add, words[:, :-1], c, scale, part, put); n = x.shape[1]; step = min(512, n)
    while n % step: step -= 1

    @again
    def some(first):
        s = put_("scores", scores(W, put_("whole", lax.dynamic_slice_in_dim(x, first, step, 1)), c)); t = lax.dynamic_slice_in_dim(words, first + 1, step, 1); u = lax.dynamic_slice_in_dim(weight, first, step, 1)
        return jnp.sum(u * (jax.nn.logsumexp(s, -1) - jnp.take_along_axis(s, t[..., None], -1)[..., 0]))
    return jnp.sum(lax.map(some, jnp.arange(0, n, step))) / jnp.maximum(jnp.sum(weight), 1)


# ---- add-on and training step ----
def new_add_on(key, c, rank=16):
    """As in PEFT: A by chance (uniform, 1 / sqrt(in)), B zero. {place: (A (blocks, rank, in), B (blocks, out, rank))}, single precision"""
    L = len(c["blocks"]); keys = jax.random.split(key, len(LAYERS)); return {k: (jax.random.uniform(q, (L, rank, i), jnp.float32, -1, 1) / math.sqrt(i), jnp.zeros((L, o, rank), jnp.float32)) for q, (k, (o, i)) in zip(keys, sizes(c).items())}


def new_state(add): zero = lambda: jax.tree.map(jnp.zeros_like, add); return dict(add=add, m=zero(), v=zero(), n=jnp.zeros((), jnp.int32))


def step(state, W, words, weight, rate, c, scale=1.0, part=256, put=None, clip=1.0):
    """One step of Adam on the add-on alone. -> new state, loss, size of the slope"""
    l, g = jax.value_and_grad(loss)(state["add"], W, words, weight, c, scale, part, put); size = jnp.sqrt(sum(jnp.sum(t * t) for t in jax.tree.leaves(g))); g = jax.tree.map(lambda t: t * jnp.minimum(1.0, clip / (size + 1e-6)), g)
    n = state["n"] + 1; f = n.astype(jnp.float32); m = jax.tree.map(lambda a, b: .9 * a + .1 * b, state["m"], g); v = jax.tree.map(lambda a, b: .999 * a + .001 * b * b, state["v"], g)
    add = jax.tree.map(lambda p, a, b: p - rate * (a / (1 - .9 ** f)) / (jnp.sqrt(b / (1 - .999 ** f)) + 1e-8), state["add"], m, v); return dict(add=add, m=m, v=v, n=n), l, size


# ---- splitting over the chips: everything that decides about it is here ----
def place(devices=None):
    """Weights lie split over all chips; every chip works on its own texts and fetches a block's weights when the block's turn comes. -> (where(name), put(kind, t))
    where: how an array lies in memory. put: how a value inside the calculation is split: "texts" by text, "whole" on every chip, "scores" by word of the vocabulary"""
    mesh = jax.sharding.Mesh(np.asarray(devices or jax.devices()), ("chips",)); S = lambda *a: NamedSharding(mesh, P(*a)); last = S(None, None, "chips")
    def where(name):
        if name == "words": return S(None, "chips")
        if name == "out": return S("chips", None)
        if name in ("o", "down", "A"): return last
        if name in LAYERS or name == "B": return S(None, "chips", None)      # by output row: writing then needs 2 sums per block instead of 8 (sampler.md)
        return S("chips") if name == "texts" else S()
    kinds = dict(texts=S("chips"), whole=S(), scores=S(None, None, "chips")); return where, lambda kind, t: lax.with_sharding_constraint(t, kinds[kind])


def put_state(state, where): both = lambda t: {k: (jax.device_put(a, where("A")), jax.device_put(b, where("B"))) for k, (a, b) in t.items()}; return dict(add=both(state["add"]), m=both(state["m"]), v=both(state["v"]), n=jax.device_put(state["n"], where("n")))


def shapes(c, dtype, where):
    """The weights as mere shapes, so that the compiler can plan memory without loading anything"""
    L, a = len(c["blocks"]), lambda name, *s: jax.ShapeDtypeStruct(s, dtype, sharding=where(name))
    return dict(words=a("words", c["words"], c["width"]), out=a("out", c["words"], c["width"]), norm=a("norm", c["width"]), blocks={**{k: a(k, L, *s) for k, s in sizes(c).items()}, **{k: a(k, L, c["width"]) for k in NORMS}})


def state_shapes(c, where, rank=16):
    """The same for the add-on and Adam"""
    s = jax.eval_shape(lambda: new_state(new_add_on(jax.random.PRNGKey(0), c, rank))); lay = lambda x, name: jax.ShapeDtypeStruct(x.shape, x.dtype, sharding=where(name)); both = lambda t: {k: (lay(a, "A"), lay(b, "B")) for k, (a, b) in t.items()}
    return dict(add=both(s["add"]), m=both(s["m"]), v=both(s["v"]), n=lay(s["n"], "n"))


# ---- the published weights, read by byte range, nothing has to be stored ----
class Web:
    def __init__(s, repo=REPO, version=VERSION): s.at = f"https://huggingface.co/{repo}/resolve/{version}/"; s.pool = cf.ThreadPoolExecutor(16); s.map = json.loads(s.get("model.safetensors.index.json"))["weight_map"]; s.heads = {}
    def get(s, file, a=None, b=None):
        for k in range(6):
            try:
                d = urllib.request.urlopen(urllib.request.Request(s.at + file, headers={"User-Agent": "python"} | ({"Range": f"bytes={a}-{b}"} if a is not None else {})), timeout=120).read()
                assert a is None or len(d) == b - a + 1, "short read"; return d
            except Exception:
                if k == 5: raise
                time.sleep(3 * 2 ** k)
    def matrix(s, name, rows=None):
        """-> numpy array of the raw 16-bit numbers (bfloat16 seen as uint16). rows: only the first rows"""
        f = s.map[name]
        if f not in s.heads: n = struct.unpack("<Q", s.get(f, 0, 7))[0]; s.heads[f] = 8 + n, json.loads(s.get(f, 8, 7 + n))
        o, h = s.heads[f]; t = h[name]; a, b = t["data_offsets"]; assert t["dtype"] == "BF16", t["dtype"]; cut = 1 << 26; shape = list(t["shape"])
        if rows: b = a + (b - a) // shape[0] * rows; shape[0] = rows
        return np.frombuffer(b"".join(s.pool.map(lambda x: s.get(f, o + x, o + min(x + cut, b) - 1), range(a, b, cut))), np.uint16).reshape(shape)


def names(c): return {"words": HEAD + "embed_tokens.weight", "out": "lm_head.weight", "norm": HEAD + "norm.weight"}, {k: [f"{HEAD}layers.{i}.{p}.weight" for i in c["blocks"]] for k, p in {**LAYERS, **NORMS}.items()}


def load(read, c, dtype, where):
    """read(name) -> raw 16-bit numbers. Block by block straight onto the chips, so ordinary memory holds one matrix at a time (Kaggle's machine may allow only about 32 GB)"""
    def lay(raw, s): x = raw.view(jnp.dtype(jnp.bfloat16)); return jax.make_array_from_callback(x.shape, s, lambda i: np.asarray(x[i], jnp.dtype(dtype)))
    def stack(k, ns):
        first = lay(read(ns[0]), one := NamedSharding(where(k).mesh, P(*tuple(where(k).spec)[1:]))); T = jax.jit(lambda: jnp.zeros((len(ns), *first.shape), dtype), out_shardings=where(k))(); put_in = jax.jit(lambda T, x, i: lax.dynamic_update_index_in_dim(T, x, i, 0), donate_argnums=0, out_shardings=where(k))
        for i, n in enumerate(ns): T = put_in(T, first if i == 0 else lay(read(n), one), i); T.block_until_ready()      # waiting keeps the pieces from piling up
        return T
    single, many = names(c); return {k: lay(read(n), where(k)) for k, n in single.items()} | dict(blocks={k: stack(k, ns) for k, ns in many.items()})


# ---- the add-on file, as PEFT writes it ----
def save_add_on(add, c, folder, rank, alpha):
    from safetensors.numpy import save_file
    out = {}
    for k, (a, b) in add.items():
        a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
        for n, i in enumerate(c["blocks"]): key = f"base_model.model.{HEAD}layers.{i}.{LAYERS[k]}"; out[key + ".lora_A.weight"], out[key + ".lora_B.weight"] = np.ascontiguousarray(a[n]), np.ascontiguousarray(b[n])
    assert all(np.isfinite(t).all() for t in out.values()); folder = Path(folder); folder.mkdir(exist_ok=True, parents=True); save_file(out, folder / "adapter_model.safetensors")
    json.dump(dict(peft_type="LORA", task_type="CAUSAL_LM", r=rank, lora_alpha=alpha, lora_dropout=0.0, bias="none", base_model_name_or_path=REPO, fan_in_fan_out=False, target_modules=sorted({p.split(".")[-1] for p in LAYERS.values()})), open(folder / "adapter_config.json", "w"), indent=1)


def read_add_on(folder, c):
    from safetensors.numpy import load_file
    t = load_file(Path(folder) / "adapter_model.safetensors"); at = lambda k, e: jnp.asarray(np.stack([t[f"base_model.model.{HEAD}layers.{i}.{LAYERS[k]}.lora_{e}.weight"] for i in c["blocks"]])); return {k: (at(k, "A"), at(k, "B")) for k in LAYERS}
