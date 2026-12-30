# Handover of the inventor, 25 December, 13:28

## What stands
- **Compare instead of judge** [M, notebook 08]: the old program judges changed code with inputs from Muse: 49 of 49 quiet planted slips, 0 of 24 false alarms. With free varied inputs 82% (76 to 88) of the quiet slips, mark 90 missed [13].
- **DEAD:** a second program of Muse as judge with free inputs, 42% false alarms (29 to 54). With valid inputs 9%, 96% caught. Printed limits do not rescue it: only 2 of the 8 false alarms in the printout break one; the rest breaks promises in words. A validity program would cost words of Muse.
- **Not certain any more:** help of a real error message, +18 (-5 to +39, 12 tasks); all 53 tasks +8 (-2 to +18) [06e]. Do not quote +23.
- **Gap over all tasks** about 1 to 2 points; the published rule most likely holds only for trained tasks: `1-gap.md`.
- **TPU idea** (difference gym): `3-tpu-idea.md`, one page with kill marks. Nothing of it has run.

## Open, in this order
1. **Notebook 15** (`kaggle-queue/(private notebook).ipynb`): coordinator reads it, then runs it. Processors only, loads 8 GB onto Kaggle. Printout to `third/15-output.txt`. H1 dead = take exercise A out of the TPU idea.
   Tested here: 11 of 11 with my own invented tasks, from the packed cells. NOT tested: loading the real files, the limits under Linux (the notebook tries them itself and stops), the running time.
2. **Notebook 16, the measurement**, points below; needs `hard_tasks.jsonl` from 15.
3. **Notebook 12** after chip scripts 39a to 39d: marks V1 to V3 in `second/judge_change.py`. Then rewrite `invention-2.md` (note at its top).
4. The critic has not read `3-tpu-idea.md` yet.

## Points for notebook 16 (about 2.2 graphics hours [W], only from Saturday's reserve, never instead of training)
- 180 tasks, 60 per band, training side, by lot. Muse writes `solve(text) -> text`, so the usual filter works.
- One try each without thinking (0.4 h). On failed ones two fresh tries and two with the real message (0.9 h, standard error about 4.6 points). 40 tasks with thinking (0.7 h). Exercises A, B, C, 60 questions each (0.25 h).
- Marks. Room: 30 to 80% of first tries fail in at least one band; with thinking at least 25% in the top band. Message: +10 or more and interval above 0 = repair rounds for app and training; below +3 or upper end below 10 = dead. Exercises: 10 to 90% solved, two of three outside = idea dead.
- Left out: a right solution in view (harms thinking models, 2607.05184), own solved examples (one cost thinking models 6 to 16 points, 2509.23196). A general lesson only if time is left (+0.8 h, sees only effects above 10 points).

## Files
`human.py`, `safe_run.py` (closed process), `vary_text.py`, `dry_human.py`, `pack_human.py`; `gap_numbers.py`, `gym_numbers.py` (arithmetic); printouts `second/06e-output.txt`, `second/13-output.txt`.

## Traps
- No program of Muse or of the data set runs on the laptop, not even for a test. Chip only through the queue.
- A saved Kaggle run loads no private dataset by itself: attach it as input.
- `second/judge_change.py` stays frozen until notebook 12 has spoken. `second/writer.py` never ran with the real engine.
- The shared `check.py` lets `random._os` through (seen by reading, nothing run). Harmless so far, all runs were on Kaggle; `safe_run.py` closes it. I did not change check.py.
- Old tasks are probably known to Muse from its making: compare with and without help, no absolute marks.
- Read the time with `date`.
