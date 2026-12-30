"""The mind reader (29 December 2026, loop round 12). NOT part of the installed app.
While Muse thinks for a long time, a second lane takes over the thought as it stands, is made to end it, and says in one line what it would answer now. The thought itself goes on and never sees this.
If that line is one number or a few words, the engine also says how likely exactly this answer was: the dial. A longer line has no honest percentage (the same thing can be said in many ways), so only "the same as at the last look" is shown.
Needs two lanes. With MUSE_SHARE_BUSY (engine v26) the second lane gets the running thought without reading it; older engines have to read it, which costs a few seconds a look."""
import difflib, http.client, json, math, re, socket, threading
from engine import NO_DATE

FIRST, EVERY, MOST = 1000, 750, 48      # words of the thought before the first look, words between two looks, words of the answer
THOUGHT = " to=self<|message|>"
END = " I have thought long enough; now the next step.<|eom|><|start|>assistant to=user<|message|>In one line, my answer as it stands now:"
NUMBER = re.compile(r"-?\d(?:[\d,./]*\d)?")


def bare(line):
    return re.sub(r"[*_`$]|\\boxed\{|\\text\{|\}", "", line).strip().rstrip(".")


def chance(line, words):
    """How likely exactly this answer was, or None if the line is more than one number or three words. words: [text, log chance] of every word."""
    numbers = {m[0]: m.span() for m in reversed(list(NUMBER.finditer(line)))}
    if len(bare(line).split()) <= 3:
        a, b = 0, len(line)
    elif len(numbers) == 1 and len(line.split()) <= 12:
        a, b = next(iter(numbers.values()))
    else:
        return None
    at, total, seen = 0, 0.0, False
    for text, log in words:
        if at < b and at + len(text) > a and re.search(r"\w", text):
            total, seen = total + log, True
        at += len(text)
    return math.exp(total) if seen else None


def alike(a, b):
    """Do two lines say the same?"""
    x, y = set(NUMBER.findall(a)), set(NUMBER.findall(b))
    return x == y if len(x) == 1 or len(y) == 1 else difflib.SequenceMatcher(None, bare(a).lower(), bare(b).lower()).ratio() > 0.8


class Peek:
    """Listens to one thought. Give heard to Engine.chat as `on`, and call close when the turn is over."""

    def __init__(self, engine, lane, messages, tools, effort, on, first=FIRST, every=EVERY):
        self.engine, self.lane, self.on, self.next, self.every = engine, lane, on, first, every
        self.body = {"messages": messages, "tools": tools or [], "chat_template_kwargs": {"reasoning_effort": effort, **NO_DATE}}
        self.parts, self.start, self.looks, self.busy, self.over, self.wire = [], None, [], False, False, None

    def heard(self, kind, text):
        self.on(kind, text)
        if kind != "think":
            self.over = True
        elif not self.over:
            self.parts.append(text)  # the engine sends one word at a time
            if len(self.parts) >= self.next and not self.busy:
                self.look()

    def look(self):
        """Take a look now, beside the running thought."""
        if not self.busy and not self.over and self.parts:
            self.busy, self.next = True, len(self.parts) + self.every
            threading.Thread(target=self.run, args=("".join(self.parts), len(self.parts)), daemon=True).start()

    def run(self, thought, n):
        try:
            if self.start is None:
                self.start = self.ask("/apply-template", self.body)["prompt"]
            d = self.ask("/completion", {"prompt": self.start + THOUGHT + thought + END, "id_slot": self.lane, "n_predict": MOST, "temperature": 0, "n_probs": 1, "cache_prompt": True, "stop": ["\n"]})
            words = [[w["token"], w["logprob"]] for w in d.get("completion_probabilities") or []]
            line, t = d["content"].strip(), d.get("timings") or {}
            if line and not self.over:
                same = 0
                while same < len(self.looks) and alike(self.looks[-1 - same]["line"], line):
                    same += 1
                p = chance(d["content"], words)
                self.looks.append({"n": n, "line": line, "sure": None if p is None else round(p, 3), "same": same, "read": t.get("prompt_n", 0), "ms": round(t.get("prompt_ms", 0) + t.get("predicted_ms", 0))})
                self.on("peek", self.looks[-1])
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
            self.next = float("inf")  # a look is an extra: if it fails, the thought goes on without it
        finally:
            self.busy = False

    def ask(self, path, body):
        self.wire = c = http.client.HTTPConnection("127.0.0.1", self.engine.port, timeout=300)
        try:
            c.connect()
            self.sock = c.sock
            if self.over:
                raise OSError("the thought is over")
            c.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
            r = c.getresponse()
            raw = r.read()
            if r.status != 200:
                raise ValueError(raw[:200])
            return json.loads(raw)
        finally:
            self.wire = None
            c.close()

    def close(self):
        """The thought is over: end a look that still runs and give the second lane's memory back."""
        self.over = True
        if self.wire is not None:
            try:
                socket.close(self.sock.detach())  # makes the engine stop at once
            except (OSError, AttributeError):
                pass
        if self.looks or self.busy:
            type(self.engine)(self.engine.port, self.lane).slot("erase")
