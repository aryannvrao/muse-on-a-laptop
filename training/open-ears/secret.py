"""Do lanes hear each other? Lane 0 reads a note with a number. Lane 1 has the same beginning, never sees the note, and is asked for the number. python secret.py"""
import random, sys, time
from common import E, start, forget
TOPIC = ["the vault in the cellar", "the train to Mysore", "the red bicycle", "the greenhouse door", "the old radio", "the ferry", "the piano shop", "the weather station"]
START = "Two helpers work on the same case. Each writes its own notes, and each may use what the other has found.\n\n"


def ask(lane, text, n=300): return E.Engine(lane=lane).chat([dict(role="user", content=START + text)], effort="low", max_tokens=n, think_max=n - 60, temperature=0)


def main():
    for ears in (None, 0):
        e = start(ears); right = 0
        try:
            for i, t in enumerate(TOPIC):
                num = str(random.Random(i).randrange(10000, 99999)); forget()
                ask(0, f"Note of helper 1: the code for {t} is {num}. It was written on the back of a receipt, next to a drawing of a cat. Please confirm the code for {t}.")
                r = ask(1, f"Helper 1 has found out the code for {t}. What is it? If you do not know it, say so. Answer in one short sentence."); a = r["message"]["content"].strip(); ok = num in a; right += ok
                print(f"  {num} {'RIGHT' if ok else '-'} | {a[:110]!r} | thought: {r['message'].get('reasoning_content', '')[:160]!r}", flush=True)
        finally: print("stopped", e.down(), flush=True); time.sleep(4)
        print(f"ears {ears}: {right} of {len(TOPIC)}", flush=True)


if __name__ == "__main__": main()
