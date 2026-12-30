# Say it, prove it, stop (28 December 2026, 15:50)
[M] measured by us, [S] read in the source, [G] my guess.

## What we found
[M] All 171 practice answers of this morning (contest problems 1,900 to 2,300, plain Muse, page 38), read by a small program:
| | right (115) | cut off at 16,000 (46) |
|---|---|---|
| Muse writes for the first time that something stands ("Thus solution solved.", "matches sample") | in 115 of 115, after 42% of the thought (middle) | in 35 of 46 |
| words that come after it | **57% of all words** | 44% |
| paragraphs after it that take something back | 0 (middle) | 1 (middle) |
| wrong turns given up in the whole thought | 0 (middle) | 4.5 (middle) |
| said before, word for word | 3% | 2% |
Example 1065/E: "Thus solution solved." is paragraph 84 of 157; the rest is "All good", "But wait", "Complexities fine".
Limits: my word lists decide what counts; the first sentence can also be about a part only (seen in the cut-off ones). Whether the PROGRAM would be right there is not measured yet.
[S] Others see the same: 41 to 52% of the words come after the final answer stands ([2605.17672](https://arxiv.org/pdf/2605.17672)).

**So the first idea of today is dead before a card was used:** cutting out wrong turns ("detours") has almost no material, Muse hardly takes any in right thoughts.

## The invention
1. Muse thinks as always. When it says itself that the whole solution stands (`says.py`, a word list, no model), a side lane writes the program at once.
2. The machine runs it on the examples of the task.
3. Right: finished. Wrong: the thought goes on at the same word; nothing is lost but the side answer.
**No training.** Known parts: trial answers during the thinking, stopped by confidence ([2504.15895](https://arxiv.org/abs/2504.15895), [2604.04930](https://arxiv.org/abs/2604.04930)). I found nobody who takes the model's own words as the signal and a real run as the proof, and goes on otherwise (two searches, so not certain).
**Why our "early bell" died and this may live:** the bell stopped blindly after equal answers (39% fewer words, but 3 of 22 lost [M]). Here the machine decides, and a wrong stop is taken back.

## Where it can fail
- Programs that pass the examples but not all tests: lost for good. Muse's later worrying might have found the fault.
- Side answers cost words (contest programs perhaps 700 to 1,200 [G]).
- Tasks without examples or tests get nothing from it. There only the trained form helps (stop or go, 42), or turning the thinking level down in the middle, which worked in our old test (650 instead of 1,069 words [M]).
- It makes Muse mainly faster. Smarter only where the limit of 12,000 words cuts a thought that already had the solution.

## Test (inside 39, tonight; mark written 15:44, before the run)
The app's own thoughts on ladder problems, stopped at up to four such places. ALIVE: at most 2 points fewer solved than the app today, with at most 75% of the words, all side answers paid. Else DEAD. Costs under 1 unit extra [G].

## The same finding for the training
`ladder/demand.py`: demands the answer at Muse's own places plus one early one and has it tested. That gives stop/go pairs exactly at the point where Muse decides to worry on. Notebook 40b uses it; it runs only if stop or go wins in 42.
