"""The chip version against home.py, with real layers of Muse (the first four: three near ones, one far one), a small word table and a random add-on. python test_muse4.py ref|chip [LAYERS]   (one after the other, because both together need too much memory)"""
import math, sys, time; from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "home")]; import home, torch
OUT = Path("SCRATCH/lookup/ref4.npz"); L = int(sys.argv[2]) if len(sys.argv) > 2 else 4; WORDS = 4096; ADD = Path.home() / ".muse-harness/add-on.gguf"


def texts():
    g = np.random.default_rng(3); T = lambda n: [int(x) for x in g.integers(1, WORDS, n)]; return [{"ids": T(210), "from": 40, "probes": [[39, T(9)], [120, T(9)], [209, T(9)]]}, {"ids": T(130), "from": 25, "probes": [[24, T(7)], [129, T(7)]]}]


def fresh():
    S = home.Shape(); S.layers = L; A = home.fresh_add_on(S, 8, "cpu", layers=range(L)); g = torch.Generator().manual_seed(5)
    for v in A.values():
        for a, b in v.values(): b.data.copy_(torch.randn(b.shape, generator=g) * 2e-3)
    return A


def weigh(said): return [[math.sin(i / 7) * .01 for i in range(len(c))] for c, _ in said]


def flat(said, add): return np.concatenate([np.concatenate([c.numpy(), *[p.numpy() for p in P]]) for c, P in said]), {f"{l}.{n}.{i}": v[i].grad.float().numpy() for l, d in add.items() for n, v in d.items() for i in (0, 1)}


if __name__ == "__main__":
    t = time.time(); add = fresh()
    if sys.argv[1] == "ref":
        m = home.Muse(dev="cpu"); m.shape.layers = L; m.T.update({n: ((d[0], WORDS, *d[2:]), k, at, size // d[1] * WORDS) for n in ("output.weight", "token_embd.weight") for d, k, at, size in [m.T[n]]}); old = {l: v for l, v in home.installed(str(ADD), "cpu", torch.bfloat16).items() if l < L}
        c, g = flat(home.step(m, add, texts(), weigh, 1., old)[0], add); np.savez(OUT, chances=c, **g); print(f"reference written, {len(c)} chances, {time.time() - t:.0f} s")
    else:
        import muse4; net = muse4.Tpu(old=ADD, layers=L, words=WORDS); print(f"loaded in {net.loaded:.0f} s"); c, g = flat(muse4.step(net, add, texts(), weigh, part=64)[0], add); np.savez(OUT.with_name(f"chip-{muse4.B16.__name__}.npz"), chances=c, **g); R = np.load(OUT); d = np.abs(c - R["chances"]); print(f"chances: largest difference {d.max():.4f}, on average {d.mean():.5f} (they lie between {R['chances'].min():.1f} and {R['chances'].max():.1f})")
        x = {k: float(np.linalg.norm(v - R[k]) / np.linalg.norm(R[k])) for k, v in g.items()}; y = {k: float((v * R[k]).sum() / np.linalg.norm(v) / np.linalg.norm(R[k])) for k, v in g.items()}; w = max(x, key=x.get); print(f"slopes: {len(x)} matrices, relative difference on average {np.mean(list(x.values())):.4f}, worst {w} {x[w]:.4f}; smallest agreement in direction {min(y.values()):.5f}; {time.time() - t:.0f} s")
        assert d.mean() < .05 and np.mean(list(x.values())) < .05 and min(y.values()) > .99      # 16-bit rounding on both sides: 31 December, home against full precision and chip against full precision are as far apart as home and chip
        print("SAME")
