import sys, os, time, threading, glob, json
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.expanduser("~/.muse-harness/app"))
from pathlib import Path
import engine as e
real = e.HOME; e.HOME = Path(sys.argv[1]); R = sys.argv[2]; e.LANES = 4
T0 = time.time(); say = lambda *a: print(f"[{time.time()-T0:5.0f}s]", *a, flush=True)
limit, peak, stop = e.graphics_limit(), [0], threading.Event()
E = e.Engine(8095); before = e.graphics_used()
wanted = lambda: (real / "wanted").stat().st_mtime if (real / "wanted").exists() else 0
w0 = wanted()
def watch():
    while not stop.wait(2):
        u = e.graphics_used() or 0; peak[0] = max(peak[0], u)
        if u > limit - 0.6 or wanted() != w0:
            say("STOP", "memory" if u > limit - 0.6 else "the user starts Muse", round(u, 2)); E.down(); os._exit(3)
threading.Thread(target=watch, daemon=True).start()
try:
    say(f"limit {limit:.2f}, used before {before:.2f}, normal memory free {e.memory_free():.1f}")
    s = E.up(); time.sleep(5)
    say(f"started in {s:.0f} s with {e.CTX} tokens and {e.LANES} lanes; graphics now {e.graphics_used():.2f}, so Muse {e.graphics_used()-before:.2f}, planned {e.need(e.LANES):.2f}; normal memory free {e.memory_free():.1f}")
    text = "\n\n".join(Path(f).read_text("utf-8", "replace") for f in sorted(glob.glob(R + "/research_notes/Team of 24 December/**/*.md", recursive=True)) if "uni" not in f.lower())
    facts = [("harbour 17", "48213"), ("the old lighthouse", "90657"), ("the red barge", "31874"), ("the north crane", "76420"), ("the salt store", "25938"), ("the tide clock", "64051"), ("the rope loft", "18396"), ("the coal pier", "57702")]
    M = [{"role": "system", "content": "You answer questions about the notes the user gives you."}]
    at = 0; size = 26000  # characters, about 8,000 tokens
    for i, (what, code) in enumerate(facts):
        part = text[at:at + size]; at += size
        M += [{"role": "user", "content": f"Notes, part {i+1}:\n{part[:size//2]}\nThe code of {what} is {code}.\n{part[size//2:]}"}, {"role": "assistant", "content": "Read."}]
        ask = facts[0] if i % 2 else facts[i // 2]
        r = E.chat(M + [{"role": "user", "content": f"What is the code of {ask[0]}? Then explain in about 80 words what part {i+1} of the notes is about."}], effort="low", max_tokens=500, think_max=200)
        t = r["timings"]; n = t["cache_n"] + t["prompt_n"] + t["predicted_n"]
        say(f"{n:6d} tokens in the chat: read {t['prompt_n']} at {t['prompt_per_second']:.0f}/s, wrote {t['predicted_n']} at {t['predicted_per_second']:.1f}/s, fact {'right' if ask[1] in r['message']['content'] else 'WRONG'}, peak {peak[0]:.2f}")
        if time.time() - T0 > float(sys.argv[3]): break
    q = [{"role": "user", "content": "List the codes of all places named in the notes."}]
    t = time.time(); ok = E.slot("save", "long.bin", 200); say(f"saved {ok} in {time.time()-t:.1f} s, {(e.HOME/'saved/long.bin').stat().st_size/1e9:.2f} GB")
    E.slot("erase"); t = time.time(); ok = E.slot("restore", "long.bin", 200); say(f"restored {ok} in {time.time()-t:.1f} s")
    r = E.chat(M + q, effort="low", max_tokens=700, think_max=300); t = r["timings"]
    say(f"after restoring: read only {t['prompt_n']} again, found {sum(c in r['message']['content'] for _, c in facts[:i+1])} of {i+1} facts")
finally:
    stop.set(); E.down(); time.sleep(4); say(f"engine stopped, graphics {e.graphics_used():.2f}, peak {peak[0]:.2f}")
