# Empty chairs: making a missing check visible
25 December, 22:23. [M] measured here, [S] source, [G] guess. No answer of Muse exists for any of this yet; the marks below were written before.

## Why
Muse finds planted slips but not MISSING checks (1 of 22 real holes, area .57 [M]). A gap has no text the model can look at; marking gaps helped by 35.7% on average in another task [S, [AbsenceBench](https://arxiv.org/abs/2506.11440), read]. Our own find of 24 December: in the FIRST reading Muse expects the missing check at the right place as its first choice in 10 of 17 real holes [M]. So the knowledge is there, it is not used.

## Version 1: a script writes the gaps into the file (`training/twins/chairs.py`)
| [M, no Muse involved] | pairs | script alone right | notes differ between the twins |
|---|---|---|---|
| my practice modules, check moved to the callers (`callers.py`) | 12 | 24 of 24 | 12 |
| my practice modules, older kinds | 24 | 41 of 48 | 17 |
| **real holes of Python's library** | 22 | not counted | **7** (any note at all: 9) |

**Verdict: not for the app.** The built pairs follow the same rule as the script, so its 24 of 24 say nothing. On real holes it can help in 7 of 22 at most. Also against it [S, [2610.32876](https://arxiv.org/abs/2610.32876), read]: true notes of a tool brought only +0.02, and false "is checked" notes cost up to 19 points. The script stays as the baseline "without Muse": whoever does not beat it has shown nothing.

## Version 2: first the empty chairs, then the guests (the one to test)
1. Muse sees only the outside: name, parameters, description, imports, the callers; NOT the body. It lists at most 8 conditions that must hold before the dangerous step.
2. Muse sees the code and answers for every item separately: the line that ensures it, or "nobody", or "not needed because ...".
3. Only the items with "nobody" go into a last short question: real flaw or not?
Close to it: checklists from a specification [S, [SPECA](https://arxiv.org/abs/2602.07513), search only], separate checking of claims (+12 points for one model, not certain for a second [S, 2610.32876]). Listing BEFORE seeing the body, for one small local model, I have not found; that is no proof that it is new.

## Test, settled before the first answer
- Texts: the 22 real holes and their repaired versions, and the caller pairs from notebook 21 (at least 40 pairs from 25 modules, else without them).
- Arms, same highest number of words in total, same thinking level: (a) plain question; (b) plain question plus one sentence "first list what must be checked"; (c) version 2; (d) the script alone.
- Counts: right = flaw called flaw and sound called sound, compared text by text (exact McNemar test).
- **Go on only if** (c) beats (a) by at least 10 points over all texts with p < .05, beats (b) by at least 5 points, finds at least 5 of the 22 real holes more than (a), and calls at most 3 repaired versions more a flaw than (a). If (b) does as well as (c), take the sentence and drop the invention.
- Weak spot: the real holes are known, old ones; Muse may have read about them. That is the same for all arms.
- Time: about 130 texts x 3 arms on Kaggle's two cards, 2 to 4 hours [G]. After Saturday's exam, not before.

## What stays in any case
`callers.py` + notebook 21: pairs in which the function without a check is the same letter by letter and only the caller decides. Google's inventor arrived at the same kind of pair on its own ("guard-hole" in round three); it proposes to train on it, about 5 hours of A100 [G]. First measure whether Muse is bad at it: if the plain arm already gets 85% or more, there is nothing to train.
