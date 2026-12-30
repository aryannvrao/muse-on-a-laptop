"""One whole learning step with the real Muse: how fast, how much memory. python check_step.py check.json FIRST LAST"""
import json, sys, time, torch
import home
T = json.load(open(sys.argv[1]))[int(sys.argv[2]):int(sys.argv[3])]; net = home.Muse(); add = home.fresh_add_on(net.shape, 16, net.dev); n = sum(len(x["ids"]) for x in T); t = time.time()
said, a, b = home.step(net, add, T, lambda said: [[1 / len(c)] * len(c) for c, _ in said]); torch.xpu.synchronize(); t = time.time() - t
size = sum(float(p.grad.pow(2).sum()) for v in add.values() for ab in v.values() for p in ab) ** .5; bad = sum(int(not torch.isfinite(p.grad).all()) for v in add.values() for ab in v.values() for p in ab); per = {l: round(sum(float(p.grad.pow(2).sum()) for ab in v.values() for p in ab) ** .5, 4) for l, v in add.items() if l % 10 == 1}
print(f"{n} words: forwards {a:.1f} s, back {b:.1f} s = {n / t:.0f} words a second for a whole step; waited {net.waited:.1f} s for the disk; most memory {torch.xpu.max_memory_allocated() / 2**30:.2f} GiB, taken {torch.xpu.max_memory_reserved() / 2**30:.2f}; push {size:.4f}, broken parts {bad}, by layer {per}")
