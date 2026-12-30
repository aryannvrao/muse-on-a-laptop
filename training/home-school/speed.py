"""How fast is the laptop's own chip for training? Small pieces only, never more than a few GB. python speed.py [words]"""
import sys, time, torch
import home
from home import *
n = int(sys.argv[1]) if len(sys.argv) > 1 else 2048; dev = "xpu"; sync = torch.xpu.synchronize; p = torch.xpu.get_device_properties(0); print(torch.__version__, p.name, "driver", p.driver_version, f"memory {p.total_memory / 2**30:.1f} GiB", flush=True)
def clock(f, times=3):
    f(); sync(); t = time.time()
    for _ in range(times): f()
    sync(); return (time.time() - t) / times
for kind in (torch.bfloat16, torch.float16):
    w, x = torch.randn(6656, 6656, device=dev, dtype=kind), torch.randn(n, 6656, device=dev, dtype=kind); t = clock(lambda: F.linear(x, w)); print(f"{kind}: {2 * n * 6656**2 / t / 1e12:.1f} million million sums a second", flush=True); del w, x
t = time.time(); net = Muse(); print(f"table of contents {time.time() - t:.1f} s, {len(net.T)} parts", flush=True); a, size = net.span(7)
for _ in range(2): t = time.time(); raw = net.fetch(a, size); print(f"one layer from the disk: {size / 2**20:.0f} MB in {time.time() - t:.3f} s", flush=True)
t = clock(lambda: raw.to(dev)); print(f"to the chip {t:.3f} s", flush=True); t = clock(lambda: net.layer(7)); print(f"layer fetched and unpacked {t:.3f} s", flush=True)
W = net.layer(7); s = net.shape; x = torch.randn(n, s.wide, device=dev, dtype=net.kind); add = fresh_add_on(s, 16, dev, layers=[7])[7]
for l, name in ((6, "near"), (7, "far")):
    with torch.no_grad(): t = clock(lambda: block(s, l, x, W, {}, 1., n, [])); print(f"{name} layer, {n} words, forwards {t:.3f} s = {n / t / s.layers:.0f} words a second for all of Muse", flush=True)
def both(l): y = x.clone().requires_grad_(); z = block(s, l, y, W, add, 1., n, []); z.backward(torch.ones_like(z))
t = clock(lambda: both(7)); print(f"far layer with add-on, forwards and back {t:.3f} s = {n / t / s.layers:.0f} words a second; most memory {torch.xpu.max_memory_allocated() / 2**30:.2f} GiB", flush=True)
