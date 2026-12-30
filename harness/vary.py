"""INPUTS WITHOUT A SINGLE WORD OF MUSE: a few recorded calls of a function are varied. What the recorded calls have in common (sorted, all different, equal lengths, a number that is the length of a list, smallest and largest value, letters used)
is mostly kept, so that the varied calls look like calls that can really happen. In one call of five nothing is kept, because three calls may agree by accident. Everything here is known: mutation fuzzing, likely promises learned from runs (Daikon), old against new program.
Improved on 225 functions that are not among the 40 test functions, by reading their inputs only (tune_vary.py): 83% of the varied calls kept the promises of the statement at first, 90% now (91% without the numbers from the program).
Numbers and letters that stand in the program itself ("if h <= 8") are tried too, with their neighbours, because changes often hide there.
vary(recorded, n, seed, program) -> up to n different calls (dictionaries of arguments), the recorded ones are not among them. No program is run here."""
import ast, copy, json, random
num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
def leaves(v):
    if isinstance(v, (list, tuple)):
        for x in v: yield from leaves(x)
    else: yield v
def up(a): return all(num(x) for x in a) and all(x <= y for x, y in zip(a, a[1:])) or all(isinstance(x, str) for x in a) and all(x <= y for x, y in zip(a, a[1:]))
key = lambda v: json.dumps(v, sort_keys=True)
def constants(program):      # -> numbers and single letters that stand in the source text
    N, C = set(), set()
    try: tree = ast.parse(program or "")
    except SyntaxError: return [], []
    for x in ast.walk(tree):
        if isinstance(x, ast.Constant) and type(x.value) in (int, float) and 1 < abs(x.value) <= 100000: N.add(x.value)
        if isinstance(x, ast.Constant) and isinstance(x.value, str) and len(x.value) <= 3: C |= set(x.value)
    return sorted(N)[:12], sorted(C)[:12]
class Learned:      # what all recorded calls have in common
    def __init__(s, R, program=None):
        s.near, s.signs = constants(program); s.names = list(R[0]); s.nums, s.chars, s.sorted, s.different, s.table, s.empty = {}, {}, set(), set(), set(), {}
        for k in s.names:
            V = [r[k] for r in R]; L = [x for v in V for x in leaves(v)]; N = [x for x in L if num(x)]; s.nums[k] = N; s.chars[k] = sorted({c for x in L if isinstance(x, str) for c in x}); s.empty[k] = any(v in ([], "") for v in V)
            if all(isinstance(v, list) for v in V):
                flat = [v for v in V if not any(isinstance(x, list) for x in v)]
                if len(flat) == len(V) and max(map(len, V), default=0) >= 3 and all(map(up, V)): s.sorted.add(k)
                if sum(map(len, V)) >= 6 and all(len(set(map(key, v))) == len(v) for v in V): s.different.add(k)
                rows = [x for v in V for x in v]
                if rows and all(isinstance(x, list) for x in rows) and all(len({len(x) for x in v}) <= 1 for v in V): s.table.add(k)
        size = lambda v: len(v) if isinstance(v, (list, str)) else None; ints = [k for k in s.names if all(type(r[k]) is int for r in R)]; sized = [k for k in s.names if all(size(r[k]) is not None for r in R)]
        s.twins = {k: {a for a in s.names if a == k or (k in sized and a in sized and all(size(r[k]) == size(r[a]) for r in R))} for k in s.names}
        s.fixed = {k: size(R[0][k]) for k in sized if len(R) > 1 and len({size(r[k]) for r in R}) == 1 and size(R[0][k]) > 2 and len({key(r[k]) for r in R}) > 1}      # always the same length, such as eight cells
        s.columns = {k: len(next(x for r in R for x in r[k])) for k in s.table if len({len(x) for r in R for x in r[k]}) == 1 and sum(len(r[k]) for r in R) > 2}      # every row has the same length in all calls: rows are records such as [from, to, cost]
        s.square = {k for k in s.table if all(r[k] and len(r[k]) == len(r[k][0]) for r in R) and any(len(r[k]) > 1 for r in R)}; s.columns = {k: c for k, c in s.columns.items() if k not in s.square}
        s.letters = {k for k in s.names for L in [[x for r in R if isinstance(r[k], list) for x in leaves(r[k]) if isinstance(x, str)]] if len(L) > 2 and len({len(x) for x in L}) == 1 and len(L[0]) > 1}      # words of equal length, such as "a==b"
        wide = lambda v: len(v[0]) if isinstance(v, list) and v and isinstance(v[0], list) else None
        s.lengths = [(k, a, d, f) for k in ints for f, m in (("rows", size), ("columns", wide)) for a in sized if (f == "rows" or a in s.table and a not in s.columns) for d in (0, 1, -1) if all(m(r[a]) is not None and r[k] == m(r[a]) + d for r in R) and max(r[k] for r in R) > 1]
        s.lengths = [x for n, x in enumerate(s.lengths) if x[0] not in {y[0] for y in s.lengths[:n]}]; tied = {x[0] for x in s.lengths}
        s.pairs = [(a, b, all(r[a] < r[b] for r in R)) for a in ints for b in ints if a != b and b not in tied and all(r[a] <= r[b] for r in R) and any(r[a] != r[b] for r in R)]      # left <= right
        s.few = {k for k in s.names if len(s.nums[k]) >= 8 and len(set(s.nums[k])) <= 4 and k not in s.columns}      # only a few values ever, such as 0 and 1 or 5, 10 and 20
        s.rising = [(k, a, b, all(x[a] < x[b] for r in R for x in r[k])) for k in s.columns for a in range(s.columns[k]) for b in range(a + 1, s.columns[k]) if all(num(x[a]) and num(x[b]) and x[a] <= x[b] for r in R for x in r[k]) and sum(len(r[k]) for r in R) >= 4]      # start before end in every row
        bounds = [("arg", b, lambda r, b=b: r[b]) for b in ints] + [("len", b, lambda r, b=b: size(r[b])) for b in sized]; s.within = []      # numbers that are positions: always below n, and next to the limit in most calls
        for k in s.names:
            G = [("flat", None)] if all(isinstance(r[k], list) and all(type(x) is int for x in r[k]) for r in R) else [("column", c) for c in range(s.columns[k])] if k in s.columns else [("one", None)] if k in ints else []
            for g, c in G:
                V = [[r[k]] if g == "one" else r[k] if g == "flat" else [x[c] for x in r[k]] for r in R]
                if not any(V) or not all(type(x) is int and x >= 0 for v in V for x in v): continue
                for w, b, f in bounds:
                    if b == k or (g == "one" and (w == "arg" or k in tied)): continue
                    B = [(max(v), f(r)) for v, r in zip(V, R) if v]
                    for d in (1, 0):
                        if B and all(x <= y - d for x, y in B) and 2 * sum(x == y - d for x, y in B) > len(B) and (min(x for v in V for x in v) >= 1 - d): s.within.append((k, g, c, w, b, d, min(1 - d, min(x for v in V for x in v)) if d else 1)); break
                    else: continue
                    break
def number(v, pool, r, near=()):
    if near and r.random() < .12:
        x = r.choice(near); x = x + r.choice((-1, 0, 0, 1)) if type(x) is int else x
        if type(x) is int and (x >= 0 or min(pool or [0]) < 0): return x
    lo, hi = (min(pool), max(pool)) if pool else (0, 9)
    if isinstance(v, float) or any(isinstance(x, float) for x in pool): return r.choice((r.choice(pool or [v]), round(r.uniform(lo, hi), 2), v))
    x = r.choice((v + 1, v - 1, r.choice(pool or [v]), r.randint(lo, hi), r.randint(lo, max(lo, min(hi, lo + 4))), 2 * v)); return x if r.random() < .15 else min(max(x, lo), max(hi, lo + 3))
def word(v, chars, r, empty, fixed=False):
    L = list(v); p = r.randrange(len(L) + 1)
    for _ in range(r.choice((1, 1, 2))):
        w = r.choice((2, 2, 3)) if fixed else r.randrange(6); i = r.randrange(len(L)) if L else 0
        if w == 0 and len(L) > 1: del L[i]
        elif w == 1 and L: L.insert(i, L[i])
        elif w == 2 and L and chars: L[i] = r.choice(chars)
        elif w == 3 and len(L) > 1: j = r.randrange(len(L)); L[i], L[j] = L[j], L[i]
        elif w == 4 and len(L) > 2: a, b = sorted(r.sample(range(len(L) + 1), 2)); L = L[a:b] or L
        elif chars and len(L) < 40: L.insert(p if p <= len(L) else 0, r.choice(chars))
    return "".join(L)
def inner(v, k, s, r):      # changes one value somewhere inside
    if isinstance(v, bool): return not v
    if num(v): return r.choice(s.nums[k]) if k in s.few and r.random() < .95 else number(v, s.nums[k], r, () if k in s.few else s.near)
    if isinstance(v, str): return word(v, s.chars[k] + (s.signs if r.random() < .1 else []), r, s.empty[k], k in s.letters or k in s.fixed)
    if isinstance(v, list) and v: i = r.randrange(len(v)); return v[:i] + [inner(v[i], k, s, r)] + v[i + 1:]
    return v
def step(kw, s, r):
    k = r.choice(s.names); v = kw[k]
    if not isinstance(v, list) or not v: kw[k] = inner(v, k, s, r); return
    w = r.randrange(8); G = [a for a in s.twins[k] if isinstance(kw[a], (list, str)) and len(kw[a]) == len(v)]; i, j = r.randrange(len(v)), r.randrange(len(v)); put = lambda a, L: kw.__setitem__(a, "".join(L) if isinstance(kw[a], str) else list(L))
    if w == 0 and len(v) > 1: [put(a, [x for n, x in enumerate(kw[a]) if n != i]) for a in G]
    elif w == 1 and len(v) < 60: [put(a, list(kw[a][:j]) + [copy.deepcopy(kw[a][i])] + list(kw[a][j:])) for a in G]
    elif w == 2: P = list(range(len(v))); r.shuffle(P); [put(a, [kw[a][n] for n in P]) for a in G]
    elif w == 3 and len(v) > 2: a0, b0 = sorted(r.sample(range(len(v) + 1), 2)); [put(a, kw[a][a0:b0]) for a in G]
    elif w == 4 and k in s.table and k not in s.columns and len(v[0]) > 1: c = r.randrange(len(v[0])); kw[k] = [x[:c] + x[c + 1:] for x in v]
    elif w == 5 and k in s.table and k not in s.columns and len(v[0]) < 30: c = r.randrange(len(v[0])); kw[k] = [x[:c] + [x[c]] + x[c:] for x in v]
    elif w == 6 and num(v[i]): kw[k] = [v[j] if n == i else x for n, x in enumerate(v)]
    else: kw[k] = inner(v, k, s, r)
def keep(kw, s, r):      # restores what the recorded calls had in common
    for k in s.columns: kw[k] = [x for x in kw[k] if len(x) == s.columns[k]] or kw[k]
    for k, a, b, strict in s.rising:
        for x in kw[k]:
            if len(x) > b and num(x[a]) and num(x[b]) and (x[a] > x[b] or strict and x[a] == x[b]): x[a], x[b] = min(x[a], x[b]), max(x[a], x[b]) + (strict and x[a] == x[b])
    for k in s.square: n = min(len(kw[k]), len(kw[k][0])) if kw[k] else 0; kw[k] = [x[:n] for x in kw[k][:n]]
    for k, n in s.fixed.items():
        v = kw[k]
        while v and len(v) < n: i = r.randrange(len(v)); v = v[:i] + v[i:i + 1] + v[i:]
        kw[k] = v[:n]
    for k in s.different:
        seen = set(); L = []
        for x in kw[k]:
            for _ in range(20):
                if key(x) not in seen: break
                x = inner(x, k, s, r) if not num(x) else x + r.choice((1, 2, 3))
            if key(x) not in seen: seen.add(key(x)); L.append(x)
        kw[k] = L
    for k, G in s.twins.items():
        n = min(len(kw[a]) for a in G if isinstance(kw[a], (list, str))) if len(G) > 1 else None
        if n is not None and any(len(kw[a]) != n for a in G):
            for a in G: kw[a] = kw[a][:n]
    for k in s.sorted: kw[k] = sorted(kw[k])
    for a, b, strict in s.pairs:
        if type(kw[a]) is int and type(kw[b]) is int and (kw[a] > kw[b] or strict and kw[a] == kw[b]): kw[a], kw[b] = min(kw[a], kw[b]), max(kw[a], kw[b]) + (strict and kw[a] == kw[b])
def tie(kw, s):      # numbers that are the length of something, and positions
    for k, a, d, f in s.lengths: v = kw[a]; kw[k] = (len(v) if f == "rows" else len(v[0]) if v else 0) + d
    for k, g, c, w, b, d, low in s.within:
        B = kw[b] if w == "arg" else len(kw[b]); n = B - d - low + 1
        if n < 1: continue
        fit = lambda x: x if low <= x <= B - d else low + (x - low) % n
        if g == "one": kw[k] = fit(kw[k])
        elif g == "flat": kw[k] = [fit(x) for x in kw[k]]; kw[k] = list(dict.fromkeys(kw[k])) if k in s.different and s.twins[k] == {k} else kw[k]
        else: kw[k] = [x[:c] + [fit(x[c])] + x[c + 1:] if type(x[c]) is int else x for x in kw[k]]
def vary(recorded, n=120, seed=1, program=None):
    R = [copy.deepcopy(x) for x in recorded]; s = Learned(R, program); r = random.Random(seed); seen = {key(x) for x in R}; out = []
    for t in range(60 * n):
        if len(out) >= n: break
        kw = copy.deepcopy(r.choice(R if not out or r.random() < .5 else out)); loose = r.random() < .2
        for _ in range(r.choice((1, 1, 2, 3, 5))): step(kw, s, r)
        if not loose: keep(kw, s, r); tie(kw, s); keep(kw, s, r); tie(kw, s)
        t = key(kw)
        if t not in seen and len(t) < 3000: seen.add(t); out.append(kw)
    return out
