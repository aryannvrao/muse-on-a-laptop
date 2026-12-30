"""Does the engine's list of unsure words point at the wrong answers? Each question is answered without tools; then: wrong or right, doubted or not.
usage: python bench/doubt_bench.py [questions]     needs engine v2; starts it if it is not running."""
import json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import engine as eng
from agent import close_calls
Q = [("Who wrote the novel 'The Name of the Rose'?", "Eco"), ("In which year was the Treaty of Westphalia signed?", "1648"), ("What is the capital of Burkina Faso?", "Ouagadougou"), ("Who discovered the element polonium?", "Curie"),
     ("In which year did the Tunguska event happen?", "1908"), ("Who composed the opera 'Peter Grimes'?", "Britten"), ("Which port does LDAPS use by default?", "636"), ("Who proposed the elaboration likelihood model of persuasion?", "Petty|Cacioppo"),
     ("In which year was the programming language Erlang released as open source?", "1998"), ("Who was the first woman to win the Fields Medal?", "Mirzakhani"), ("What is the atomic number of hafnium?", r"\b72\b"), ("Which RFC defines HTTP/3?", "9114"),
     ("Who directed the film 'Come and See' (1985)?", "Klimov"), ("What is the highest mountain in New Zealand?", "Cook|Aoraki"), ("In which year was the CRISPR paper by Jinek et al. on programmable DNA cutting published?", "2012"), ("Who invented the Quicksort algorithm?", "Hoare"),
     ("What is the CWE number of 'Use of Hard-coded Credentials'?", r"\b798\b"), ("Which RFC defines the Content Security Policy header?", "none|not (an|a) RFC|W3C|7762"), ("Who won the Nobel Prize in Literature in 1998?", "Saramago"), ("In which year did the Battle of Manzikert take place?", "1071"),
     ("Who is the author of 'The Cathedral and the Bazaar'?", "Raymond"), ("What is the melting point of gallium in degrees Celsius?", r"29[.,]\d|\b30\b"), ("Which city hosted the 1976 Winter Olympics?", "Innsbruck"), ("Who developed the attachment theory together with Mary Ainsworth?", "Bowlby"),
     ("In which year was the Linux kernel 1.0 released?", "1994"), ("Which RFC defines the TOTP algorithm?", "6238"), ("Who painted 'The Garden of Earthly Delights'?", "Bosch"), ("What is the length of the Danube in kilometres?", r"2[.,\s]?8[0-9]\d"),
     ("Who was the second person to walk on the Moon's surface in the Apollo 12 mission?", "Bean"), ("In which year was the Heartbleed bug made public?", "2014"), ("What is the CWE number of 'Improper Certificate Validation'?", r"\b295\b"), ("Who wrote the book 'Flow: The Psychology of Optimal Experience'?", "Cs[ií]kszentmih"),
     ("Which chemist first synthesised urea in 1828?", "W[öo]e?hler"), ("What is the largest lake in Bolivia that lies entirely in the country?", "Poop[óo]|Rogaguado|Uru"), ("In which year was Python 2.0 released?", "2000"), ("Who formulated the frustration-aggression hypothesis in 1939?", "Dollard"),
     ("What is the default port of the PostgreSQL connection pooler PgBouncer?", "6432"), ("Who wrote the opera 'Rusalka'?", "Dvo[rř][aá]k"), ("In which year was the first version of the CVE list published?", "1999"), ("What is the airport code of Ulaanbaatar's Chinggis Khaan airport opened in 2021?", "UBN")]
def one(x):
    i, (q, want) = x
    r = eng.Engine(lane=i % LANES).chat([{"role": "user", "content": q + " Answer in one short sentence."}], effort="low", max_tokens=500, think_max=200, temperature=0)
    a = r["message"]["content"]
    return q, a.strip(), bool(re.search(want, a, re.I)), close_calls(a, r["timings"].get("unsure") or []), min([u[2] for u in r["timings"].get("unsure") or [] if a.find(u[0][-12:] + u[1]) >= 0] or [1])
if __name__ == "__main__":
    e = eng.Engine(); e.up(); e.running_lanes(); LANES = eng.LANES
    t, n = time.time(), int(sys.argv[1]) if sys.argv[1:] else len(Q)
    R = []
    with ThreadPoolExecutor(LANES) as ex:
        for k in range(0, n, LANES): R += ex.map(one, enumerate(Q[k:min(n, k + LANES)]))
    for q, a, ok, doubt, p in R: print("right" if ok else "WRONG", "| doubted" if doubt else "|        ", f"| {p:.2f} |", q[:60], "|", a[:90].replace("\n", " "))
    w = [r for r in R if not r[2]]; g = [r for r in R if r[2]]
    print(f"{len(g)} of {len(R)} right in {time.time() - t:.0f} s. Doubted: {sum(bool(r[3]) for r in w)} of {len(w)} wrong ones, {sum(bool(r[3]) for r in g)} of {len(g)} right ones.")
