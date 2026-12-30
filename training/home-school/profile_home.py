"""Where does the time of a learning step go? One layer, real numbers."""
import sys, time, torch
import home
from home import *
sync = torch.xpu.synchronize; net = Muse(); s = net.shape; n = int(sys.argv[1]) if len(sys.argv) > 1 else 1290; add = fresh_add_on(s, 16, net.dev, layers=[7])[7]
def clock(name, f, times=4):
    f(); sync(); t = time.time()
    for _ in range(times): r = f()
    sync(); t = (time.time() - t) / times; print(f"{name:44} {t * 1000:7.1f} ms", flush=True); return r
raw = net.fetch(*net.span(7)); clock("to the chip", lambda: raw.to(net.dev)); a = net.span(7)[0]; on = raw.to(net.dev); b = {k: on[v[2] - a:v[2] - a + v[3]] for k, v in net.T.items() if k.startswith("blk.7.")}
for k in ("ffn_up", "attn_q", "attn_v"): d, t, *_ = net.T[f"blk.7.{k}.weight"]; clock("unpack " + k, lambda: torch.cat([net.unpack(t, c, d[0]) for c in b[f"blk.7.{k}.weight"].split(len(b[f"blk.7.{k}.weight"]) // d[1] * 4096)]))
W = clock("whole layer fetched and unpacked", lambda: net.layer(7)); x = net.embed(list(range(1000, 1000 + n)))
for l in (6, 7):
    with torch.no_grad(): clock(f"layer {l}: forwards, no add-on", lambda: block(s, l, x, W, {}, 1., n, [])); clock(f"layer {l}: forwards, with add-on", lambda: block(s, l, x, W, add, 1., n, []))
    g = torch.randn_like(x); clock(f"layer {l}: forwards and back, no add-on", lambda: block(s, l, x.clone().requires_grad_(), W, {}, 1., n, []).backward(g)); clock(f"layer {l}: forwards and back, with add-on", lambda: block(s, l, x.clone().requires_grad_(), W, add, 1., n, []).backward(g))
with torch.no_grad():
    z = norm(x, W["ffn_norm"]); clock("norm", lambda: norm(x, W["ffn_norm"])); clock("ffn gate", lambda: F.linear(z, W["ffn_gate"])); u = F.linear(z, W["ffn_gate"]); clock("silu times up", lambda: F.silu(u) * u); clock("ffn down", lambda: F.linear(u, W["ffn_down"])); clock("q", lambda: F.linear(z, W["attn_q"]))
    q = torch.randn(n, 32, 128, device=net.dev, dtype=net.kind); k = q[:, :2]; m = torch.ones(512, n, dtype=torch.bool, device=net.dev).tril(); clock("attention, 512 words", lambda: attend(q[:512], k, k, m)); clock("rope", lambda: rope(q, torch.arange(n, device=net.dev)))
clock("word table", lambda: net.head(), 1); print(f"pure matrix time for {n} words: {2 * n * 535e6 / 19e12 * 1000:.0f} ms")
