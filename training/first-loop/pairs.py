"""From marked tries to training pairs. Knows no model by name: the chat template of the model's own files does the writing.
Settings "way": "solve" (these pairs), "stopgo" (stop or go, stopgo.py, needs settings["demanded"]) or "both". "kinds": only these of solve / short.
python pairs.py SETTINGS.json      reads settings["tries"] (jsonl of practise.py: id, take, cls, tokens, thinking, text, end), writes settings["pairs"]
A pair = two of Muse's own tries at the SAME problem: a right one, and one that was wrong or never finished ("solve"); or two right ones of clearly different length ("short").
BY THE RULE OF THE EXAM (29 December, as soon as settings["demanded"] is there): exam and app ask every cut-off thought for its answer. In the small training of 43d, 67 of 74 cut-off thoughts had the right answer ready then, so nine of ten lessons taught only handing in, and 43f found no gain in thinking. Hence a cut-off try counts by its answer at the cut, and the lessons are taken in this order: SORTS."""
import collections, hashlib, json, random, sys
from pathlib import Path
CUT = "\u241e\u241e"      # marks the place where an unfinished thought stops
SORTS = ("solve", "stood", "unsure", "hand")      # finished and right against wrong at the limit | cut off with the answer standing, against wrong at the limit | against a cut-off try nobody asked | against one that had the answer too (teaches only handing in)
LEAST = 40      # so many pairs have to come together before the two weak sorts at the end are left out


def saved(path):
    """{number of a cut-off try: share of right answers when it was asked just before the cut} (demand.py: the last place of a try that was cut off)"""
    M = collections.defaultdict(lambda: collections.defaultdict(list)); [M[s["n"]][s["place"]].append(s["ok"]) for s in map(json.loads, open(path, encoding="utf-8")) if s["first"] == "open"]; return {n: sum(m[max(m)]) / len(m[max(m)]) for n, m in M.items()}


def choose(rows, per_problem=3, ratio=.7, seed=1, end=None):
    """-> [(id, kind, good, bad)]. Every try is used at most twice; pairs that solve something come before pairs that only save words. end = saved(): the lessons follow the rule of the exam."""
    by = collections.defaultdict(list); out = []; at = {id(r): None if end is None else end.get(n, .5) for n, r in enumerate(rows) if r["cls"] == "open"}      # None: as before 29 December; .5: never asked, or right only sometimes
    for r in rows:
        if r["cls"] in ("solved", "wrong", "slow", "open", "none") and r.get("thinking"): by[r["id"]].append(r)
    for i, v in sorted(by.items()):
        g = random.Random(f"{seed} {i}"); right = sorted((r for r in v if r["cls"] == "solved"), key=lambda r: r["tokens"]); bad = [r for r in v if r["cls"] != "solved"]; g.shuffle(bad)
        low, stood = [b for b in bad if not at.get(id(b))], [b for b in bad if at.get(id(b)) == 1]; mid = [b for b in bad if 0 < (at.get(id(b)) or 0) < 1]
        P = [("solve", a, b) for b in low for a in right] + [("stood", a, b) for b in low for a in stood] + [("unsure", a, b) for b in mid for a in right] + [("hand", a, b) for b in stood for a in right] + [("short", a, b) for b in reversed(right) for a in right if a["tokens"] <= ratio * b["tokens"]]; used = collections.Counter(); n = 0
        for kind, a, b in P:
            if n < per_problem and used[id(a)] < 2 and used[id(b)] < 1: used[id(a)] += 1; used[id(b)] += 1; n += 1; out.append((i, kind, a, b))
    return out


def held(i, share):      # by the contest, not by the pair: no problem stands on both sides
    return int(hashlib.sha256(("held " + str(i).split("/")[0]).encode()).hexdigest(), 16) % 1000 < 1000 * share


def written(tok, question, r, level, line=""):
    """(question, what the model wrote) as word numbers, exactly as the template writes them; an unfinished try ends where it was cut."""
    more = dict(reasoning_effort=level) if level else {}; q = [dict(role="system", content=line)] * bool(line) + [dict(role="user", content=question)]; head = tok.apply_chat_template(q, tokenize=False, add_generation_prompt=True, **more); done = r["end"] == "stop"
    m = dict(role="assistant", content=r.get("text") or "") | dict.fromkeys(("reasoning_content", "reasoning"), r["thinking"])
    if not done: m = m | (dict(content=m["content"] + CUT) if m["content"] else dict.fromkeys(("reasoning_content", "reasoning"), r["thinking"] + CUT) | dict(content="x"))
    full = tok.apply_chat_template(q + [m], tokenize=False, add_generation_prompt=False, **more); assert full.startswith(head), "the template writes the question differently before an answer"
    said = full[len(head):]; probe = " ".join(r["thinking"].split()[:4]); assert " ".join(said.split()).find(probe) >= 0, "the template drops the thoughts"
    if not done: said = said[:said.index(CUT)]
    ids = lambda x: tok(x, add_special_tokens=False)["input_ids"]; return ids(head), ids(said)


def main(s, tok=None, question=None):
    if tok is None: from transformers import AutoTokenizer; tok = AutoTokenizer.from_pretrained(s["model"], revision=s.get("revision"))
    if question is None:
        import ladder; T = {t["id"]: t for t in json.loads(Path(s["tasks"]).read_text("utf-8"))}; question = lambda i: ladder.question(T[i])
    rows = [json.loads(l) for f in ([s["tries"]] if isinstance(s["tries"], str) else s["tries"]) for l in open(f, encoding="utf-8")]; out, long, way = dict(learn=[], held=[]), 0, s.get("way", "solve")
    more = dict(learn=[], held=[])
    if way != "solve":      # "stopgo" or "both": thoughts stopped early (demand.py)
        import demand, stopgo; more = stopgo.build(demand.found(s["tries"], s["demanded"]), tok, question, s["longest"], s.get("held", .15), s.get("level"), s.get("line", ""))
    end = saved(s["demanded"]) if s.get("demanded") and Path(s["demanded"]).exists() else None; C = choose(rows, s.get("per_problem", 3), s.get("ratio", .7), end=end) if way != "stopgo" else []
    if end is not None: nth = collections.Counter(); C = [(nth.update([c[:2]]) or nth[c[:2]], c) for c in C]; random.Random(1).shuffle(C); C = [c for _, c in sorted(C, key=lambda x: (SORTS.index(x[1][1]) if x[1][1] in SORTS else 9, x[0]))]      # the best sort first, in it every problem once before any twice
    import fit; took, spare, room_for_forks = collections.Counter(), [], s["words"] / (3 if C else 1) if s.get("words") else 1e18      # stopping in time mostly saves words, thinking rightly is the aim: at most a third of the reading goes to "stop or go", more only if the rest is not needed
    L, more["learn"], spent = more["learn"], [], 0
    for q in L: c = fit.cost(q); fits = spent + c <= room_for_forks; (more["learn"] if fits else spare).append(q); spent += c * fits
    for i, kind, a, b in C:
        weak = kind in SORTS[2:]
        if ("solve" if kind in SORTS else kind) not in s.get("kinds", ("solve", "short")) or weak and len(out["learn"]) >= LEAST: continue
        (ask, good), (_, bad) = (written(tok, question(i), r, s.get("level"), s.get("line", "")) for r in (a, b)); room = s["longest"] - len(ask)
        if len(good) > room and kind != "stood": long += 1; continue      # a right try is never cut: its end is the point. One whose answer stood at the cut may lose its last words
        good = good[:room]
        q = dict(id=i, kind="solve" if kind in SORTS else kind, sort=kind, ask=ask, good=good, bad=bad[:min(room, len(good)) if b["cls"] == "open" else room]); where = "held" if held(i, s.get("held", .15)) else "learn"
        if where == "learn" and s.get("words") and spent + fit.cost(q) > s["words"]: continue      # no more than one pass can read
        spent += fit.cost(q) * (where == "learn"); took[kind + " " + where] += 1; out[where].append(q)      # an unfinished try is compared over the same stretch: its later words teach nothing and cost the most
    for q in spare: c = fit.cost(q); fits = spent + c <= s["words"]; more["learn"] += [q] * fits; spent += c * fits
    [out[k].extend(more[k]) for k in out]
    if end is not None: print(f"BY THE RULE OF THE EXAM: {len(end)} cut-off tries were asked at the cut, {sum(v == 1 for v in end.values())} had the answer every time, {sum(v == 0 for v in end.values())} never | lessons {dict(took)}", flush=True)
    n = collections.Counter(p["kind"] for p in out["learn"]); w = sum(len(p["good"]) + len(p["bad"]) for p in out["learn"]); Path(s["pairs"]).write_text(json.dumps(out), "utf-8")
    print(f"PAIRS: {len(rows)} tries -> {len(out['learn'])} to learn from {dict(n)}, {len(out['held'])} held back, {long} too long | {w} trained words per pass", flush=True); return out


if __name__ == "__main__": main(json.loads(Path(sys.argv[1]).read_text("utf-8")))
