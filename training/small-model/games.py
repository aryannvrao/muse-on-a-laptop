"""Invented puzzles with a knob for difficulty. The right answer is computed here, never written by a model; every number of the seed gives a new puzzle.
make(kind, level, seed) -> (question, key); right(kind, key, answer) -> bool. LEARN: kinds that may be practised. NEW: kinds that only ever stand in the exam."""
import ast, collections, functools, heapq, itertools, random, re
from fractions import Fraction
END = "\n\nThink it through. The last line of your reply must start with \"Answer:\" and give only the result."      # until 29 December the line showed "<your answer>", and small models copied that
NAMES = "Ada Ben Cleo Dan Eva Finn Gus Hana Ivo Jun".split()


def numbers(l, g):
    while True:
        v = [g.randint(1, 20) for _ in range(l + 2)]; w = [Fraction(x) for x in v]
        while len(w) > 1:
            g.shuffle(w); a, b = w.pop(), w.pop(); o = g.choice("++--**/"); w.append(a + b if o == "+" else a - b if o == "-" else a * b if o == "*" else a / b if b else a + b)
        if w[0].denominator == 1 and 9 < w[0] < 400 and w[0] not in v: break
    return f"Use each of the numbers {', '.join(map(str, v))} exactly once, together with + - * / and brackets, to make {w[0]}. The answer is the expression, without an equals sign.", [sorted(v), int(w[0])]


def program(l, g):
    v = [g.randint(2, 30) for _ in range(3)]; p, q = g.sample([2, 3, 4, 5], 2); a, b, c = (g.choice(["a, b = b, a + c", "b = (b * 3 + i) % 97", "c = c + a - i", "a = (a + b) % 61", "c, a = a, c + 2", "b = b // 2 + c"]) for _ in range(3))
    code = f"a, b, c = {v[0]}, {v[1]}, {v[2]}\nfor i in range({2 + 3 * l}):\n    if (a + i) % {p} == 0:\n        {a}\n    elif b % {q} == 1:\n        {b}\n    else:\n        {c}\n    a = a % 83\nprint(a + b + c)"
    out = []; exec(code, {"print": out.append, "range": range}); return f"What does this Python program print?\n\n{code}", str(out[0])


def path(l, g):
    n = 4 + 2 * l; E = {tuple(sorted((i, (i + 1) % n))): g.randint(4, 30) for i in range(n)}
    while len(E) < min(2 * n - 1, n * (n - 1) // 2 - 1): E[tuple(sorted(g.sample(range(n), 2)))] = g.randint(5, 45)
    N = collections.defaultdict(list); [(N[a].append((b, w)), N[b].append((a, w))) for (a, b), w in E.items()]; end = n // 2; far, Q = {}, [(0, 0)]
    while Q:
        d, x = heapq.heappop(Q)
        if x not in far: far[x] = d; [heapq.heappush(Q, (d + w, y)) for y, w in N[x]]
    s = list(E.items()); g.shuffle(s); return "Roads between towns, usable both ways, with their lengths:\n" + "\n".join(f"{chr(65 + a)}-{chr(65 + b)}: {w}" for (a, b), w in s) + f"\nHow long is the shortest way from A to {chr(65 + end)}?", str(far[end])


def liars(l, g):
    n = 3 + l
    while True:
        S = []
        for i in range(n):
            j, k = g.sample([x for x in range(n) if x != i], 2); t = g.randint(0, 3); m = g.randint(1, n - 1)
            S.append([(f"{NAMES[j]} is a liar.", lambda v, j=j: not v[j]), (f"{NAMES[j]} and {NAMES[k]} are of the same kind.", lambda v, j=j, k=k: v[j] == v[k]), (f"At least {m} of us tell the truth.", lambda v, m=m: sum(v) >= m), (f"{NAMES[j]} tells the truth or {NAMES[k]} is a liar.", lambda v, j=j, k=k: v[j] or not v[k])][t])
        fit = [v for v in itertools.product([0, 1], repeat=n) if all(bool(f(v)) == bool(x) for (_, f), x in zip(S, v))]
        if len(fit) == 1 and 0 < sum(fit[0]) < n: break
    return f"Each of {n} people either always tells the truth or always lies.\n" + "\n".join(f"{NAMES[i]} says: {t}" for i, (t, _) in enumerate(S)) + "\nWho tells the truth? Give all their names, separated by commas.", ",".join(NAMES[i] for i in range(n) if fit[0][i]).lower()


def rewrite(l, g):
    while True:
        R = [("".join(g.choice("XYZ") for _ in range(2)), "".join(g.choice("XYZ") for _ in range(g.choice([1, 2, 3])))) for _ in range(3)]
        if len({a for a, _ in R}) < 3 or any(a == b for a, b in R): continue
        s = first = "".join(g.choice("XYZ") for _ in range(5 + l)); k = 0
        while k < 2 + 2 * l and (r := next((r for r in R if r[0] in s), None)) and len(s) < 30: s = s.replace(r[0], r[1], 1); k += 1
        if k == 2 + 2 * l and s: break
    return f"Start with the text {first}. In every step take the first rule of this list whose left side occurs in the text, and replace its leftmost occurrence by the right side:\n" + "\n".join(f"{i + 1}. {a} -> {b}" for i, (a, b) in enumerate(R)) + f"\nWhat is the text after {k} steps?", s.lower()


def subsets(l, g):
    v = sorted(g.sample(range(1, 12 + 4 * l), 4 + l)); t = sum(g.sample(v, (4 + l) // 2)); return f"How many different subsets of {{{', '.join(map(str, v))}}} have the sum {t}?", str(sum(sum(c) == t for k in range(1, len(v) + 1) for c in itertools.combinations(v, k)))


def remainders(l, g):
    m = g.sample([5, 7, 8, 9, 11, 13], 2 + (l > 2)); x = g.randint(40, 60 * 3 ** l); d = g.choice([3, 4, 5]) if l and l % 2 == 0 else 0; r = [x % k for k in m]; ok = lambda y: all(y % k == a for k, a in zip(m, r)) and (not d or sum(map(int, str(y))) % d == sum(map(int, str(x))) % d)
    return "Find the smallest positive whole number that leaves " + ", ".join(f"remainder {a} when divided by {k}" for k, a in zip(m, r)) + (f", and whose digit sum leaves remainder {sum(map(int, str(x))) % d} when divided by {d}" if d else "") + ".", str(next(y for y in itertools.count(1) if ok(y)))


def jobs(l, g):
    J = [(a := g.randint(0, 10 + 2 * l), a + g.randint(2, 7), g.randint(3, 25)) for _ in range(4 + 2 * l)]; best = {}
    for a, b, w in sorted(J, key=lambda j: j[1]): best[b] = max([best.get(b, 0), max([v for e, v in best.items() if e <= a], default=0) + w])
    return "Jobs with start, end and pay. Only one job can be done at a time; a job may start exactly when another ends:\n" + "\n".join(f"{a} to {b}: {w}" for a, b, w in J) + "\nWhat is the highest total pay?", str(max(best.values()))


def grid(l, g):
    h, w = (3 + l // 2, 3 + (l + 1) // 2) if l else (2, g.randint(4, 9))
    while True:
        B = set(g.sample([(i, j) for i in range(h) for j in range(w) if (i, j) not in ((0, 0), (h - 1, w - 1))], 1 + l)); f = functools.cache(lambda i, j: 0 if i < 0 or j < 0 or (i, j) in B else 1 if (i, j) == (0, 0) else f(i - 1, j) + f(i, j - 1))
        if f(h - 1, w - 1) > 1: break
    return "A map; # is blocked:\n" + "\n".join("".join("#" if (i, j) in B else "." for j in range(w)) for i in range(h)) + "\nHow many ways lead from the top left to the bottom right cell, if every step goes one cell right or one cell down and never onto a blocked cell?", str(f(h - 1, w - 1))


def coins(l, g):
    c = sorted(g.sample(range(3, 12 + 5 * l), 3)); D = [0] + [99999] * (25 * l + 60)
    for i in range(1, len(D)): D[i] = 1 + min([D[i - k] for k in c if k <= i], default=99999)
    t = g.choice([i for i in range(15 * l + 10, len(D)) if D[i] < 99999]); return f"There are only coins worth {c[0]}, {c[1]} and {c[2]}, as many of each as you like. What is the smallest number of coins that pays exactly {t}?", str(D[t])


def order(l, g):
    n = 3 + l; v = NAMES[:n]; g.shuffle(v); P = list(itertools.permutations(v)); C = []; at = {x: i for i, x in enumerate(v)}
    while len(P) > 1:
        a, b = g.sample(v, 2); k = g.randint(0, 2); a, b = (a, b) if at[a] < at[b] else (b, a); d = at[b] - at[a]
        t, f = [(f"{a} finished before {b}.", lambda p: p.index(a) < p.index(b)), (f"{a} and {b} finished {'next to each other' if d == 1 else 'not next to each other'}.", lambda p: (abs(p.index(a) - p.index(b)) == 1) == (d == 1)), (f"Exactly {d - 1} runner{'s' * (d != 2)} finished between {a} and {b}.", lambda p: abs(p.index(a) - p.index(b)) == d)][k]; Q = [p for p in P if f(p)]
        if len(Q) < len(P): P = Q; C.append(t)
    q = g.randint(1, n); g.shuffle(C); return f"{', '.join(sorted(v))} ran a race without ties.\n" + "\n".join(C) + f"\nWho finished in place {q}?", v[q - 1].lower()


LEARN = dict(numbers=numbers, program=program, path=path, liars=liars, rewrite=rewrite, subsets=subsets, remainders=remainders, jobs=jobs); NEW = dict(grid=grid, coins=coins, order=order); LEVELS = (1, 2, 3, 4, 5, 6)


def make(kind, level, seed): q, key = (LEARN | NEW)[kind](level, random.Random(f"{kind} {level} {seed}")); return q + END, key


def value(x):      # numbers, + - * / and brackets only; nothing is executed
    if isinstance(x, ast.Constant) and type(x.value) is int: return Fraction(x.value), [x.value]
    if isinstance(x, ast.BinOp) and type(x.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div):
        (a, u), (b, v) = value(x.left), value(x.right); return {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b, ast.Div: lambda: a / b}[type(x.op)](), u + v
    raise ValueError(x)


def answer(text):
    """The last "Answer: ..." line, else the last box, else the last "the answer is ...". Until 29 December boxes without the word were not read and every * was deleted, also the one that means "times"."""
    t = re.sub(r"\\(?:text|mathrm|textbf|mathbf)\s*\{([^{}]*)\}", r"\1", text or ""); t = re.sub(r"<(?:your )?answer>", "", t.replace("**", "").replace("`", "").replace("$", ""), flags=re.I); box = re.findall(r"\\boxed\s*\{([^{}]*)\}", t); t = re.sub(r"\\boxed\s*\{([^{}]*)\}", r"\1", t)
    m = [x.strip() for x in re.findall(r"answer\s*[:=]\s*([^\n]*\S[^\n]*)", t, re.I)] or box or re.findall(r"\banswer is:?\s+([^\n]+?)(?:\.\s|\.?$)", t, re.I | re.M); a = re.sub(r"^(?:(?:final\s+)?answer\s*[:=]\s*)+", "", m[-1], flags=re.I).strip().rstrip(".").strip().strip("*").strip() if m else ""; return a or None


def right(kind, key, a):
    if a is None: return False
    if kind == "numbers":
        try: v, used = value(ast.parse(a.split("=")[0].replace("\u00d7", "*").replace("\\times", "*").replace("\\cdot", "*").replace("\\div", "/").replace("\\left", "").replace("\\right", "").replace("[", "(").replace("]", ")").replace("\u00f7", "/").replace("\u2212", "-").strip()[:200], mode="eval").body); return v == key[1] and sorted(used) == key[0]
        except (SyntaxError, ValueError, ZeroDivisionError, RecursionError): return False
    if kind == "liars": return ",".join(sorted(re.findall(r"[a-z]+", re.sub(r"\band\b", " ", a.lower())))) == key
    if kind in ("rewrite", "order"): return re.sub(r"[^a-z]", "", a.lower()) == key
    m = re.fullmatch(r"[^\d-]*(-?\d+)(?:\.0+)?\D*", a.replace(",", "").replace("\\", "")); return bool(m) and int(m[1]) == int(key)
