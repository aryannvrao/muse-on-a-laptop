"""Where do Muse's words go, and how much could each idea save at most? python spend.py FILE_OR_FOLDER...   (tape.jsonl of the lab, or history.jsonl)
Every written word is counted once, for the first idea that fits. These are upper limits: nobody can tell from a recording whether the run would still have ended well."""
import collections, json, re, sys
from pathlib import Path
try: import tape
except ImportError: sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parent.parent)); import tape
LOOK_TOOLS, LOOKS = {"read", "grep", "glob", "find", "find_tools", "web", "docs", "look"}, r"(ls|cat|head|tail|grep|rg|find|wc|pwd|file|stat|tree|which|echo|sed -n|git (status|log|diff|show)|(python3? -m )?pytest|python3? --version|(npm|cargo|go) test|sort|uniq|cut|true|cd|type|du|df|env|uname|id|whoami)\b"
IDEAS = {"look": "thinking before a turn that only looks or runs the tests", "again": "the same call again, nothing changed since", "same": "lines of a file written again unchanged", "twice": "code thought out word for word, then written", "answer": "the final answer written once more after the check", "check": "other words after the reminder to check the work", "rest": "everything else"}


def looks(name, a):
    if name in LOOK_TOOLS: return True
    c = str(a.get("command", "")); return name == "bash" and bool(c) and not re.search(r"(?<![0-9&])>(?!&|\s*/dev/null)|<<|\btee\b|sed -i", c) and all(re.match(LOOKS, p.strip()) for p in re.split(r"&&|\|\||[;|\n]", re.sub(r"'[^']*'|\"[^\"]*\"", "''", c)) if p.strip() and not p.strip().startswith("#"))


def turns(f):
    """-> [(message, words written or None, words read, minutes since the start, a check reminder came before)]"""
    rows = [json.loads(l) for l in open(f, encoding="utf-8")]; out, told, note = [], False, re.compile(r"^\[automatic (reminder|check)")
    if rows and "kind" in rows[0]:
        for a in tape.load(f)["asks"]:
            if "reply" not in a: continue
            told = told or any(m["role"] == "user" and note.match(m.get("content") or "") for m in a["messages"]); t = a["reply"].get("timings", {}); out.append((a["reply"]["message"], t.get("predicted_n"), t.get("prompt_n", 0), a["at"] / 60, told, a["messages"]))
        return out
    past = []
    for m in rows:
        if m.get("role") == "assistant": out.append((m, None, 0, 0, told, list(past)))
        told = told or m.get("role") == "user" and bool(note.match(m.get("content") or "")); past.append(m)
    return out


def spend(f):
    c, files, done, n, answers = collections.Counter(), collections.defaultdict(set), set(), 0, 0
    for m, wrote, read, _, told, before in turns(f):
        for b in before[n:]:      # what Muse has seen of files so far
            if b["role"] == "tool": files["seen"] |= {l.strip() for l in (b.get("content") or "").splitlines() if len(l.strip()) > 14}
        n = len(before); think, calls = m.get("reasoning_content") or "", []
        for x in m.get("tool_calls") or []:
            try: calls.append((x["function"]["name"], json.loads(x["function"]["arguments"])))
            except ValueError: calls.append((x["function"]["name"], {}))
        body = "\n".join(str(v) for _, a in calls for v in (a.values() if isinstance(a, dict) else [])); whole = len(think) + len(m.get("content") or "") + len(body) + 20 * len(calls); w = (wrote or whole / 3.4) / max(1, whole)
        look = bool(calls) and all(looks(k, a) for k, a in calls); key = json.dumps(calls, sort_keys=True); c["turns"] += 1; c["look turns"] += look; c["read"] += read; c["written"] += w * whole; c["thinking"] += w * len(think); c["calls"] += w * len(body)
        left = w * whole
        def take(k, size): nonlocal left; s = min(left, w * size); c[k] += s; left -= s
        if told and not calls and answers: take("answer", whole)
        elif told: take("check", whole)
        elif calls and key in done: take("again", whole)
        elif look: take("look", len(think))
        else:
            new = [l.strip() for k, a in calls for l in str(a.get("content") or a.get("new") or a.get("command") or "").splitlines() if len(l.strip()) > 14]; same = [l for l in new if l in files["seen"]] if any(k == "write" for k, _ in calls) else []
            take("same", sum(map(len, same))); take("twice", sum(len(l) for l in new if l not in same and l in think))
        answers += not calls and bool(m.get("content")); c["rest"] += left; done = {key} | (done if look else set()); files["seen"] |= {l.strip() for l in body.splitlines() if len(l.strip()) > 14}
    return c


def report(F, speed=20.0, reading=300.0):
    C = [spend(f) for f in F]; c = sum(C, collections.Counter()); W = max(1, c["written"]); n = max(1, len(C)); t = W / speed + c["read"] / reading
    print(f"{len(C)} runs | per run: {c['turns'] / n:.1f} turns ({c['look turns'] / max(1, c['turns']):.0%} only look), {W / n:.0f} words written ({c['thinking'] / W:.0%} thinking, {c['calls'] / W:.0%} calls), {c['read'] / n:.0f} read | at {speed:.0f} written and {reading:.0f} read per second {t / n / 60:.1f} min, writing is {W / speed / t:.0%}")
    for k, name in IDEAS.items(): print(f"  {c[k] / W:4.0%}  {name}" + (f"  -> at most {t / max(1e-9, t - c[k] / speed):.2f} times faster" if k != "rest" else ""))
    save = sum(c[k] for k in IDEAS if k != "rest"); print(f"  all ideas together: at most {t / max(1e-9, t - save / speed):.2f} times faster"); return c


if __name__ == "__main__":
    F = [q for p in map(Path, sys.argv[1:]) for q in ([p] if p.is_file() else sorted(p.rglob("tape.jsonl")) or sorted(p.rglob("history.jsonl")))]; report(F)
