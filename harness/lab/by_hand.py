"""Changes written by hand that compete in the improvement loop (31b) against the current harness. python by_hand.py OUT.json
Both come from spend.py's look at old runs: Muse writes its final answer twice, and thinks longest before it has seen the failing test."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
CHANGES = [
    {"name": "answer-once", "why": "After the check before the end Muse writes the whole answer again, even if nothing changed (7% of all words in two runs). Now one word is enough and the first answer counts.", "edits": [
        ["agent.py", "steps, checked, empty, told, late = 0, 0, 0, set(), 0", "steps, checked, empty, told, late, kept = 0, 0, 0, set(), 0, None"],
        ["agent.py", "            if not calls:\n                if self.plain or not self.checks", """            if not calls and kept and re.fullmatch(r"\\W*fine\\W*", m["content"], re.I):
                if len(self.tools.backups) > kept[1]:  # the first answer no longer fits
                    kept = None
                    self.add({"role": "user", "content": "[automatic message] You changed files after your answer, so write your full final answer to the user now."})
                    continue
                m = {**m, "content": kept[0]}
            if not calls:
                if self.plain or not self.checks"""],
        ["agent.py", "                checked += 1\n", "                checked, kept = checked + 1, (m[\"content\"], len(self.tools.backups))\n"],
        ["agent.py", "If something is wrong, fix it. Then write your full final answer to the user again.", "If something is wrong, fix it, then write your full final answer to the user again. If you changed nothing and your answer stands, reply only with: FINE"]]},
    {"name": "evidence-first", "why": "Muse's longest thinking came before it had run the failing tests (17% of all words in two runs). The error message often makes that thinking short.", "edits": [
        ["agent.py", "with a tool instead of guessing.\n", "with a tool instead of guessing. As long as you have not seen the failing test or the error message yourself, don't work out the solution in your thoughts: get it on the screen first.\n"]]}]


def patched(change, root=ROOT):
    """-> {file: new text}; every old text has to be there exactly once."""
    out = {}
    for f, old, new in change["edits"]:
        s = out.get(f) or (root / f).read_text("utf-8"); assert s.count(old) == 1, (change["name"], s.count(old), old[:60]); out[f] = s.replace(old, new)
    return out


if __name__ == "__main__":
    for c in CHANGES: patched(c)
    Path(sys.argv[1]).write_text(json.dumps(CHANGES, ensure_ascii=False, indent=1), "utf-8"); print(len(CHANGES), "changes fit the current harness")
