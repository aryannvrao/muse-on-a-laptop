"""Practice, held-back and exam problems for home school from Omni-MATH (Apache 2.0): whole numbers of at least two digits (hard to guess), none that stands in one of our exams. python -E -P choose.py
The first choice (difficulty 5 and more, 639 problems) was far too hard for 3,000 words: 0 of 9 right. The easier ones (2 to below 5) were added behind it, so that every problem keeps its use."""
import json, random, re
from pathlib import Path
import pyarrow.parquet as q
H = Path(__file__).parent / "problems"; plain = lambda t: re.sub(r"[^a-z0-9]", "", t.lower()); P = Path("SCRATCH/hear/maths")
old = {plain(r["problem"])[:90] for f in P.glob("*.parquet") for r in q.read_table(f).to_pylist() if r.get("problem")}; R = [json.loads(l) for l in open(H / "omni.jsonl", encoding="utf-8")]; out, seen = [json.loads(l) for l in open(H / "chosen.jsonl", encoding="utf-8")], set(); first = len(out); seen |= {plain(r["text"])[:90] for r in out}
for n, r in enumerate(R):
    t, a, k = r["problem"].strip(), str(r["answer"]).strip(), plain(r["problem"])[:90]
    if re.fullmatch(r"[1-9]\d{1,6}", a) and 2 <= float(r["difficulty"]) < 5 and 60 < len(t) < 900 and "[asy]" not in t and k not in old and k not in seen: seen.add(k); out.append(dict(id=f"omni/{n}", text=t, answer=a, hard=float(r["difficulty"]), source=r["source"]))
new = out[first:]; random.Random(29).shuffle(new); out[first:] = new; print(len(old), "exam problems compared,", len(out), "chosen")
for i, r in enumerate(new): r["use"] = "exam" if i % 5 in (3, 4) else "held" if i % 5 == 2 and i % 10 == 2 else "learn"
import collections; print(collections.Counter(r["use"] for r in out), collections.Counter(r["source"] for r in out).most_common(5), collections.Counter(r["hard"] for r in out)); (H / "chosen.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), "utf-8")
