"""How small a gain does the ladder show? Invented Muse of height 2300 with a gain in height; a problem is harder or easier for Muse than its number says (spread 250); one try per arm, paired by problem."""
import random
def run(n, gain, tries=1, repeats=600, height=2300, spread=250, low=1600, high=3400):
    r, hit, mean = random.Random(7), 0, 0
    for _ in range(repeats):
        d = []
        for i in range(n):
            x = low + (high - low) * i / n + r.gauss(0, spread); p = [1 / (1 + 10 ** ((x - height - g) / 400)) for g in (0, gain)]; d.append(sum(r.random() < p[1] for _ in range(tries)) / tries - sum(r.random() < p[0] for _ in range(tries)) / tries)
        m = sum(d) / n; s = (sum((v - m) ** 2 for v in d) / (n - 1) / n) ** .5; hit += m > 1.96 * s; mean += m
    return hit / repeats, 100 * mean / repeats
if __name__ == "__main__":
    for n, t in ((120, 1), (168, 1), (168, 4)):
        print(f"{n} problems, {t} tries per arm:", " | ".join("gain %d = %+.1f points, found in %.0f%%" % (g, b, 100 * a) for g in (50, 100, 200) for a, b in [run(n, g, t)]))
