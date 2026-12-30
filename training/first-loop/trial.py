"""Before a long run: does the training fit on this card with the longest thoughts, and how fast is it? python trial.py SETTINGS.json LONGEST [TEXT.json]
One real training step with made-up lessons of full length (text of the practice problems), through the same program as later. Nothing of it is kept. Ends with an error if the card is too small."""
import json, sys
from pathlib import Path
import fit


def lessons(words, longest):
    """words: any real text as word numbers. One short long-type pair (for the check of the loss), one pair and one decision at full length."""
    w = (words * (1 + 3 * longest // len(words)))[:3 * longest]; a, n = 600, longest - 600; two = [w[longest], next(x for x in w[longest:] if x != w[longest])]
    learn = [dict(id="0/A", kind="solve", ask=w[:300], good=w[300:900], bad=w[900:1500]), dict(id="1/A", kind="solve", ask=w[:a], good=w[a:a + n], bad=w[longest:longest + n]), dict(id="2/A", kind="stop", ask=w[:longest - 2], good=[two[0], w[7]], bad=[two[1]], scale=.5)]
    return dict(learn=learn, held=[dict(learn[0], id="3/A"), dict(learn[2], id="4/A", kind="go", ask=w[5:900], good=learn[2]["bad"], bad=learn[2]["good"])])


if __name__ == "__main__":
    from transformers import AutoTokenizer
    s, longest = json.loads(Path(sys.argv[1]).read_text("utf-8")), int(sys.argv[2]); tok = AutoTokenizer.from_pretrained(s["model"], revision=s.get("revision")); text = "\n\n".join(t["description"] or "" for t in json.loads(Path(sys.argv[3] if len(sys.argv) > 3 else s["tasks"]).read_text("utf-8"))); ids = tok(text[:400000], add_special_tokens=False)["input_ids"]
    p = Path(s["out"]).parent / "trial.pairs.json"; p.write_text(json.dumps(lessons(ids, longest)), "utf-8"); d = fit.main(s | dict(pairs=str(p), out=str(Path(s["out"]).parent / "trial"), longest=longest, passes=1, pack=3, minutes=12, worse=99.)); print("TRIAL", json.dumps(dict(longest=longest, speed=round(d["speed"]), memory=round(d["memory"], 1), moved=d["moved"])), flush=True)
