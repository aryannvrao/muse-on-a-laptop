"""Are the numbers unpacked from Muse's file the same as with llama.cpp's own Python code? A few rows of every kind."""
import collections, sys, types, torch; sys.modules["yaml"] = types.ModuleType("yaml")      # only needed for things not used here
sys.path.insert(0, "SCRATCH/src/llama.cpp-b13614/gguf-py"); from gguf import quants, GGMLQuantizationType as G
import home
net = home.Muse(dev="cpu", kind=torch.float32 if "32" in sys.argv else torch.bfloat16); seen = collections.Counter(v[1] for v in net.T.values()); print({G(k).name: n for k, n in seen.items()})
for t in seen:
    if t < 2: continue
    n, (d, _, at, size) = next((k, v) for k, v in net.T.items() if v[1] == t); per = size // d[1]; b = net.fetch(at + 3 * per, 5 * per); mine = net.unpack(t, b, d[0]).float(); real = torch.from_numpy(quants.dequantize(b.numpy().reshape(5, -1), G(t)).copy())
    print(n, G(t).name, "largest difference", f"{(mine - real).abs().max():.2e}", "of", f"{real.abs().max():.2e}", "mean", f"{(mine - real).abs().mean() / real.abs().mean():.2e}")
