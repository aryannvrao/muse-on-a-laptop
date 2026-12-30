"""Does the answer reach Muse, and how much does it have to read? Compares browse.research with opening the first page (6,000 characters, as the older browser tool does)."""
import re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import browse
Q = [("When was the Vulkan 1.0 specification released?", "2016"), ("Who proposed the cognitive dissonance theory in psychology?", "Festinger"), ("What is the default isolation level of PostgreSQL transactions?", "read committed"),
     ("How many neurons does the human brain have on average?", "86 billion|86,000"), ("What does the SameSite=Lax cookie attribute do?", "cross-site|top-level"), ("Which HTTP status code means Too Many Requests?", "429"),
     ("Python: remove duplicates from a list while keeping order", r"dict\.fromkeys|seen"), ("What is the time complexity of Python's built-in sort (Timsort)?", r"n log|log n|log\s*n"), ("Who wrote the book Thinking, Fast and Slow?", "Kahneman"),
     ("What is the maximum length of a TLS record plaintext fragment?", "16384|2\\^?14|16 ?KB|16 kilobytes"), ("In CSS, how do you center a div vertically with flexbox?", "align-items"), ("What is the Bobo doll experiment about?", "Bandura|aggress"),
     ("How do parameterized queries prevent SQL injection?", "separat|parameter|placeholder"), ("What does the git command reflog show?", "HEAD|tips of branches|history"), ("What is the boiling point of nitrogen in kelvin?", r"77\.\d|77 K"), ("When did Windows 10 support end?", "October 14, 2025|14 October 2025|October 2025")]
def one(q):
    q, want = q
    t = time.time()
    try: new = browse.research(q)
    except browse.WebError as e: new = f"[{e}]"
    took = time.time() - t
    try:
        u = browse.search(q, 1)[0][1]; old = browse.load(u)[1][:6000]
    except (browse.WebError, IndexError) as e: old = ""
    return q, bool(re.search(want, new, re.I)), len(new), took, bool(re.search(want, old, re.I)), len(old)
if __name__ == "__main__":
    R = []
    for q in Q:
        R.append(one(q)); r = R[-1]; time.sleep(7)  # as slowly as Muse asks: Wikipedia refuses bursts
        print(f"{'yes' if r[1] else ' no'} {r[2]:5} characters {r[3]:4.1f} s | first page {'yes' if r[4] else ' no'} {r[5]:5} | {r[0]}", flush=True)
    n = len(R); print(f"answer there: {sum(r[1] for r in R)}/{n} with {sum(r[2] for r in R) // n // 4} tokens on average; first page: {sum(r[4] for r in R)}/{n} with {sum(r[5] for r in R) // n // 4}")
