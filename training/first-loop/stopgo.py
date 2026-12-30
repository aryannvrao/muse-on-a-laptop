"""Stop or go, proven by the machine. Our own step beyond LoCo (2611.04814): no second model judges which thoughts were superfluous.
A finished thought is stopped at several places and the answer is demanded there; the machine marks it. From the first place on where every answer is right, the rest of the thought was superfluous
  -> "stop": from here, answering is better than what the model really did, thinking on.
At the last place before where every answer was wrong, although the whole thought led to a right one
  -> "go":   from here, thinking on is better than answering.
So nearly every solved problem teaches something, also those that are always solved. Knows no model by name."""
import collections, random
import pairs
SHARES, NEXT = (.2, .35, .5, .65, .8), 1200      # places as shares of the thought; letters of the original thought that stand for "thinking on"
STOP, BETA = 2, .5      # the decision is one word: go on, or end the thought (two words where the end sign needs its own); strength of the pull. Both ways stand behind the same beginning, so one pass measures both. (28 December: with whole answers and the strength for long tries the training blew up, pair loss 0.7 -> 41)


def places(thinking, shares=SHARES, least=300):
    """Paragraph ends nearest to the shares, as positions in the text."""
    ends = [i for i in range(len(thinking) - 1) if thinking.startswith("\n\n", i) and least <= i <= len(thinking) - least]; return sorted({min(ends, key=lambda e: abs(e - s * len(thinking))) for s in shares}) if ends else []


def probes(rows, per_problem=2, seed=1):
    """-> [(row, place)]: where answers have to be demanded. Solved tries first, then ones cut at the limit."""
    by = collections.defaultdict(list); [by[r["id"]].append(r) for r in rows if r["cls"] in ("solved", "open") and r.get("thinking")]; out = []
    for i, v in sorted(by.items()): random.Random(f"{seed} {i}").shuffle(v); v.sort(key=lambda r: r["cls"] != "solved"); out += [(r, p) for r in v[:per_problem] for p in places(r["thinking"])]
    return out


def choose(row, marks):
    """marks {place: [(right?, answer), ...]} -> [(kind, place, answer)]"""
    P, first = sorted(marks), None
    for p in reversed(P):
        if not all(ok for ok, _ in marks[p]): break
        first = p
    out = [("stop", first, min((a for _, a in marks[first]), key=len))] if first is not None else []; wrong = [p for p in P if (first is None or p < first) and not any(ok for ok, _ in marks[p])]
    if row["cls"] == "solved" and wrong: out.append(("go", wrong[-1], max((a for _, a in marks[wrong[-1]]), key=len)))
    return out


def pair(tok, question, row, kind, place, answer, level=None, line=""):
    """The same beginning, two ways on. The question part ends where the two ways part."""
    t = row["thinking"]; (head, stop), (_, go) = (pairs.written(tok, question, r, level, line) for r in (dict(thinking=t[:place], text=answer, end="stop"), dict(thinking=t[:place] + t[place:place + NEXT], text="", end="length")))
    n = next(i for i, (a, b) in enumerate(zip(stop, go)) if a != b); a, b = stop[n:n + STOP], go[n:n + 1]; good, bad = (a, b) if kind == "stop" else (b, a); return dict(id=row["id"], kind=kind, ask=head + stop[:n], good=good, bad=bad, scale=BETA)


def build(found, tok, question, longest, share=.15, level=None, line="", most=None, seed=1):
    """found [(row, marks)] -> {"learn", "held"}; at most twice as many of one kind as of the other, or the model would only learn to be short (or long). Thoughts that were cut off although their answer stood come first, up to half of the stops: there the word decides over right and wrong."""
    X = [(r, *c) for r, m in found for c in choose(r, m) if c[2].strip()]; random.Random(seed).shuffle(X); X.sort(key=lambda x: x[0]["cls"] == "solved"); n = collections.Counter(x[1] for x in X); cap = 2 * max(1, min(n["stop"], n["go"])); seen, out, late, long = collections.Counter(), dict(learn=[], held=[]), 0, 0
    for r, kind, place, answer in X:
        cut = r["cls"] != "solved"
        if seen[kind] >= cap or most and sum(seen.values()) >= most or cut and late >= cap // 2: continue
        p = pair(tok, question(r["id"]), r, kind, place, answer, level, line)
        if len(p["ask"]) + max(len(p["good"]), len(p["bad"])) <= longest and p["good"] and p["bad"]: seen[kind] += 1; late += cut; out["held" if pairs.held(r["id"], share) else "learn"].append(p)
        else: long += 1
    [random.Random(seed).shuffle(v) for v in out.values()]      # fit.py weighs the sorts by the first few
    print(f"PAIRS: stop or go, {len(found)} thoughts -> {len(out['learn'])} to learn from, {len(out['held'])} held back, found {dict(n)}, used {dict(seen)}, {late} of them from thoughts that were cut off, {long} too long", flush=True); return out
