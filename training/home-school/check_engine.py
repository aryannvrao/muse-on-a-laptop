"""Does the home trainer compute the same Muse as the real engine? Recorded chances of the engine, word by word. python check_engine.py check.json FIRST LAST"""
import json, sys, time, torch
import home
T = json.load(open(sys.argv[1]))[int(sys.argv[2]):int(sys.argv[3])]; net = home.Muse(); said, t, _ = home.step(net, {}, T, None); n = sum(len(x["ids"]) for x in T)
for x, (c, _) in zip(T, said):
    r = torch.tensor(x["real"]); k = min(len(r), len(c)); d = c[:k] - r[:k]; print(f"{x['id']:9} {k} words: here {c[:k].mean():.4f}, engine {r[:k].mean():.4f}, first 60 {c[:60].mean():.3f} / {r[:60].mean():.3f}, difference per word {d.abs().mean():.4f}, largest {d.abs().max():.2f}")
print(f"{n} words read in {t:.1f} s = {n / t:.0f} a second, waited {net.waited:.1f} s for the disk; most graphics memory {torch.xpu.max_memory_allocated() / 2**30:.2f} GiB, taken {torch.xpu.max_memory_reserved() / 2**30:.2f}")
