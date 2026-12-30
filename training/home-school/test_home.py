"""Tests of the home trainer on tiny made-up models, on the processor. Run: python test_home.py (any Python with torch; the last test also needs transformers)."""
import struct, sys, tempfile
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent)); import home
from home import MATRICES, NORMS, Shape, block, fresh_add_on, norm, places, step
torch.set_num_threads(2)
S = Shape(layers=8, wide=32, inner=64, heads=4, groups=2, head=8, near=5, words=50, step=4)


class Tiny:
    """The same three doors as Muse, with made-up numbers."""
    def __init__(s, shape=S, seed=0):
        g = torch.Generator().manual_seed(seed); s.shape, s.dev, s.kind = shape, "cpu", torch.float64; z = shape; q, k = z.heads * z.head, z.groups * z.head; r = lambda *d: torch.randn(*d, generator=g, dtype=torch.float64) / d[-1] ** .5
        size = dict(attn_q=(q, z.wide), attn_k=(k, z.wide), attn_v=(k, z.wide), attn_gate=(q, z.wide), attn_output=(z.wide, q), ffn_gate=(z.inner, z.wide), ffn_up=(z.inner, z.wide), ffn_down=(z.wide, z.inner))
        s.L = [{n: r(*size[n]) * 2 for n in MATRICES} | {n: 1 + .3 * r(z.head if "_q_" in n or "_k_" in n else z.wide) for n in NORMS} for _ in range(z.layers)]; s.E, s.table, s.last = r(z.words, z.wide), r(z.words, z.wide) * 9, 1 + .1 * r(z.wide)
    def layer(s, l, then=None): return s.L[l]
    def embed(s, ids): return norm(s.E[torch.tensor(ids)])
    def head(s): return s.table, s.last


def filled(shape=S, layers=None):
    add = fresh_add_on(shape, 3, "cpu", layers=layers); g = torch.Generator().manual_seed(5)
    for v in add.values():
        for a, b in v.values(): b.data = torch.randn(b.shape, generator=g) * .1
    return add

TEXTS = [dict(ids=[3, 7, 1, 9, 22, 4, 5, 8, 13, 2, 40, 6, 17], **{"from": 4}, probes=[[6, [11, 12, 30]], [10, [11, 12, 31]]]), dict(ids=[3, 9, 9, 1, 0, 14, 21], **{"from": 2})]


def whole(net, add, t, much, lowest=0):      # the same model as one ordinary computation
    s = net.shape; P = [(p, len(w)) for p, w in t.get("probes", ())]; n = len(t["ids"]); x = net.embed(t["ids"] + [i for _, w in t.get("probes", ()) for i in w])
    for l in range(s.layers): x = block(s, l, x, net.L[l], add.get(l, {}), much, n, P)
    y = s.soft * torch.tanh(norm(x, net.last) @ net.table.T * s.times / s.soft); return torch.log_softmax(y.float(), -1)


def test_step_is_the_ordinary_gradient():
    for layers in (None, range(5, 8)):
        net, add, much = Tiny(), filled(layers=layers), .7; w = [[.5, -1, 2, 0, 1, 1, -.3, .2, .1], [1., 0, 1, -2, .5]]
        def weigh(said):
            assert [len(c) for c, _ in said] == [9, 5] and [len(p) for p in said[0][1]] == [3, 3] and said[1][1] == []; return w
        said, *_ = step(net, add, TEXTS, weigh, much); mine = {(l, n, i): add[l][n][i].grad.clone() for l in add for n in add[l] for i in (0, 1)}; [setattr(p, "grad", None) for v in add.values() for ab in v.values() for p in ab]; loss = 0
        for t, u, (c, probes) in zip(TEXTS, w, said):
            y = whole(net, add, t, much); a, n = t["from"], len(t["ids"]); c2 = torch.stack([y[i - 1, t["ids"][i]] for i in range(a, n)]); assert torch.allclose(c.double(), c2.double(), atol=1e-5); loss = loss - (c2 * torch.tensor(u)).sum(); at = n
            for (place, words), p in zip(t.get("probes", ()), probes): p2 = torch.stack([y[place, words[0]]] + [y[at + k - 1, words[k]] for k in range(1, len(words))]); assert torch.allclose(p, p2.float(), atol=1e-5); at += len(words)
        loss.backward(); assert set(add) == set(layers or range(8))
        for (l, n, i), g in mine.items(): assert torch.allclose(g, add[l][n][i].grad, atol=1e-5, rtol=1e-3) and g.abs().sum() > 0, (l, n, i)


def test_probe_changes_nothing_and_sees_only_the_past():
    net, add = Tiny(), filled(); t = TEXTS[0]; plain = dict(t, probes=[]); a, b = step(net, add, [t], None)[0][0], step(net, add, [plain], None)[0][0]; assert torch.allclose(a[0], b[0], atol=1e-5)
    other = dict(t, ids=t["ids"][:7] + [1, 2, 3, 4, 5, 6]); c = step(net, add, [other], None)[0][0]; assert torch.allclose(a[1][0], c[1][0], atol=1e-5) and not torch.allclose(a[1][1], c[1][1], atol=1e-4)
    alone = step(net, add, [{"ids": t["ids"][:7] + t["probes"][0][1], "from": 7}], None)[0][0][0]; assert torch.allclose(alone, a[1][0], atol=1e-5)      # a probe says what the text cut there would say


def test_unpacking():
    g = np.random.default_rng(1); rows, cols = 3, 512; b = g.integers(0, 256, (rows, 2, 136), dtype=np.uint8); b[..., :2] = np.frombuffer(np.float16(g.random((rows, 2))).tobytes(), np.uint8).reshape(rows, 2, 2); want = np.empty((rows, cols), np.float32)
    for r in range(rows):
        for k in range(2):
            c = b[r, k]; d = np.frombuffer(c[:2].tobytes(), np.float16)[0]; h = int(c[2]) | int(c[3]) << 8
            for i in range(8):
                s = (int(c[4 + i // 2]) >> 4 * (i % 2)) & 15 | (h >> 2 * i & 3) << 4
                for j in range(16): q = int(c[8 + i * 16 + j]); o = k * 256 + i * 32 + j; want[r, o], want[r, o + 16] = float(d) * (s - 32) * home.CODES[q & 15], float(d) * (s - 32) * home.CODES[q >> 4]
    for kind, near in ((torch.bfloat16, .012), (torch.float16, .002)): assert np.allclose(home.unpack4(torch.from_numpy(b.copy()).flatten(), rows, cols, home.pairs_of_codes("cpu", kind), kind).float().numpy(), want, rtol=near, atol=1e-6)
    b = g.integers(0, 256, (rows, 2, 210), dtype=np.uint8); b[..., 208:] = np.frombuffer(np.float16(g.random((rows, 2)) / 99).tobytes(), np.uint8).reshape(rows, 2, 2)
    for r in range(rows):
        for k in range(2):
            c = b[r, k]; d = float(np.frombuffer(c[208:].tobytes(), np.float16)[0]); sc = c[192:208].view(np.int8)
            for half in range(2):
                ql, qh, s, o = c[half * 64:], c[128 + half * 32:], sc[half * 8:], k * 256 + half * 128
                for l in range(32):
                    for i, v in enumerate((int(ql[l]) & 15 | (int(qh[l]) & 3) << 4, int(ql[l + 32]) & 15 | (int(qh[l]) >> 2 & 3) << 4, int(ql[l]) >> 4 | (int(qh[l]) >> 4 & 3) << 4, int(ql[l + 32]) >> 4 | (int(qh[l]) >> 6) << 4)): want[r, o + i * 32 + l] = d * int(s[2 * i + l // 16]) * (v - 32)
    assert np.allclose(home.unpack6(torch.from_numpy(b.copy()).flatten(), rows, cols, torch.float16).float().numpy(), want, rtol=.003, atol=1e-6)


def test_same_as_the_official_code():
    from transformers.models.muse_glimmer.configuration_muse_glimmer import MuseGlimmerTextConfig; from transformers.models.muse_glimmer.modeling_muse_glimmer import MuseGlimmerTextModel
    c = MuseGlimmerTextConfig(vocab_size=50, hidden_size=32, intermediate_size=64, num_hidden_layers=8, num_attention_heads=4, num_key_value_heads=2, head_dim=8, sliding_window=5, rope_parameters={"rope_type": "default", "rope_theta": 500000.}); c._attn_implementation = "eager"; m = MuseGlimmerTextModel(c).double().eval(); net = Tiny()
    turn = lambda w, h: w.view(h, S.head // 2, 2, -1).transpose(1, 2).reshape(w.shape)      # the file keeps the two halves of a turning pair side by side, the official code far apart
    with torch.no_grad():
        m.embed_tokens.weight.copy_(net.E); m.norm.weight.copy_(net.last)
        for l, (y, W) in enumerate(zip(m.layers, net.L)):
            W["attn_q_norm"], W["attn_k_norm"] = torch.full((8,), 3.87), torch.ones(8); a = y.self_attn; assert (a.sliding_window is None) == (l % 4 == 3)
            for p, n in ((a.q_proj, "attn_q"), (a.k_proj, "attn_k"), (a.v_proj, "attn_v"), (a.o_proj, "attn_output"), (a.gate_proj, "attn_gate"), (y.mlp.gate_proj, "ffn_gate"), (y.mlp.up_proj, "ffn_up"), (y.mlp.down_proj, "ffn_down")): p.weight.copy_(turn(W[n], S.heads if n == "attn_q" else S.groups) if n in ("attn_q", "attn_k") else W[n])
            for p, n in ((y.input_layernorm, "attn_norm"), (y.post_attention_layernorm, "post_attention_norm"), (y.pre_feedforward_layernorm, "ffn_norm"), (y.post_feedforward_layernorm, "post_ffw_norm")): p.weight.copy_(W[n] - 1)
        ids = TEXTS[0]["ids"]; want = m(input_ids=torch.tensor([ids])).last_hidden_state[0]; x = net.embed(ids)
        for l in range(8): x = block(S, l, x, net.L[l], {}, 1., len(ids), [])
        mine = norm(x, net.last); assert torch.allclose(mine.double(), want.double(), atol=1e-4), (mine - want).abs().max()



def test_small_model_same_as_the_official_code():
    from transformers import Qwen3Config, Qwen3ForCausalLM
    c = Qwen3Config(vocab_size=50, hidden_size=32, intermediate_size=64, num_hidden_layers=3, num_attention_heads=4, num_key_value_heads=2, head_dim=8, rope_parameters={"rope_type": "default", "rope_theta": 1000000.}, tie_word_embeddings=True); c._attn_implementation = "eager"; torch.manual_seed(3); m = Qwen3ForCausalLM(c).double().eval()
    z = Shape(style="qwen3", layers=3, wide=32, inner=64, heads=4, groups=2, head=8, words=50, soft=None, eps=c.rms_norm_eps, base=1000000., step=4, names=tuple(n for n in MATRICES if n != "attn_gate")); net = Tiny(z)
    with torch.no_grad():
        for p in m.parameters(): p.mul_(4).add_(.02)
        net.embed = lambda ids: m.model.embed_tokens.weight.detach()[torch.tensor(ids)]; net.table, net.last = m.model.embed_tokens.weight.detach(), m.model.norm.weight.detach()
        net.L = [dict(attn_q=a.q_proj.weight, attn_k=a.k_proj.weight, attn_v=a.v_proj.weight, attn_output=a.o_proj.weight, ffn_gate=y.mlp.gate_proj.weight, ffn_up=y.mlp.up_proj.weight, ffn_down=y.mlp.down_proj.weight, attn_norm=y.input_layernorm.weight, ffn_norm=y.post_attention_layernorm.weight, attn_q_norm=a.q_norm.weight, attn_k_norm=a.k_norm.weight) for y in m.model.layers for a in [y.self_attn]]; net.L = [{k: v.detach() for k, v in w.items()} for w in net.L]
        ids = TEXTS[0]["ids"]; want = torch.log_softmax(m(input_ids=torch.tensor([ids])).logits[0].float(), -1); want = torch.stack([want[i - 1, ids[i]] for i in range(4, len(ids))])
    said = step(net, {}, [TEXTS[0]], None)[0][0]; assert torch.allclose(said[0], want, atol=1e-4), (said[0], want)
    add = filled(z); assert "attn_gate" not in add[0]; w = [[1., -1, .5, 0, 1, 1, 1, 1, 2]]; step(net, add, [TEXTS[0]], lambda said: w, 1.); assert all(p.grad.abs().sum() > 0 for v in add.values() for ab in v.values() for p in ab)



def test_small_file_and_melting():
    """A made-up Qwen3 file is read, and the add-on worked into the numbers says the same as the add-on beside them."""
    import types; sys.modules.setdefault("yaml", types.ModuleType("yaml")); sys.path.insert(0, "SCRATCH/src/llama.cpp-b13614/gguf-py"); import gguf
    d = Path(tempfile.mkdtemp()); f = gguf.GGUFWriter(str(d / "a.gguf"), "qwen3"); f.add_block_count(2); f.add_embedding_length(32); f.add_feed_forward_length(64); f.add_head_count(4); f.add_head_count_kv(2); f.add_key_length(8); f.add_layer_norm_rms_eps(1e-6); f.add_rope_freq_base(1e6); g = np.random.default_rng(2)
    size = dict(attn_q=(32, 32), attn_k=(16, 32), attn_v=(16, 32), attn_output=(32, 32), ffn_gate=(64, 32), ffn_up=(64, 32), ffn_down=(32, 64)); r = lambda *s: (g.normal(size=s) / 5).astype(np.float16); f.add_tensor("token_embd.weight", r(50, 32)); f.add_tensor("output_norm.weight", np.ones(32, np.float32))
    for l in range(2): [f.add_tensor(f"blk.{l}.{n}.weight", r(*s)) for n, s in size.items()]; [f.add_tensor(f"blk.{l}.{n}.weight", np.ones(s, np.float32)) for n, s in (("attn_norm", 32), ("ffn_norm", 32), ("attn_q_norm", 8), ("attn_k_norm", 8))]
    f.write_header_to_file(); f.write_kv_data_to_file(); f.write_tensors_to_file(); f.close(); net = home.Small(d / "a.gguf", "cpu", torch.float32); assert (net.shape.layers, net.shape.wide, net.shape.words, net.shape.base) == (2, 32, 50, 1e6); add = filled(net.shape)
    home.melt(d / "a.gguf", d / "b.gguf", add); a, b, c = step(net, add, TEXTS, None)[0], step(home.Small(d / "b.gguf", "cpu", torch.float32), {}, TEXTS, None)[0], step(net, {}, TEXTS, None)[0]; assert torch.allclose(a[0][0], b[0][0], atol=.004) and not torch.allclose(a[0][0], c[0][0], atol=.05)


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_") and (len(sys.argv) < 2 or sys.argv[1] in n): f(); print("ok", n, flush=True)
