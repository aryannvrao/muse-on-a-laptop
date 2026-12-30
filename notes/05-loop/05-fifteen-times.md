# Speed, memory, long conversations and "15 times" (27 Dec 2026)

[M] measured, [C] calculated, [G] guess or from papers.

## Where the time goes
- Old test job (cart_bug, 23 Dec, two runs) [M]: 4,273 and 2,817 words written, about 2,600 read. In the first run writing took 301 of 304 seconds. **Fewer written words and a faster engine are the only big levers for such jobs.** Reading, tools and memory hardly count there.
- `muse-harness/lab/spend.py` counts every written word once, for the first idea that fits. In these two runs (old harness, one easy job, words split by letters): thinking before a turn that only looks or runs the tests 17%, other words after the check at the end 20%, final answer written twice 7%, unchanged lines written again 3%. All out: **at most 1.9 times** faster.

## Towards 15 times, same job
| Step | words | words/s | minutes | together |
|---|---|---|---|---|
| 23 Dec [M] | 4,273 | 14.2 | 5.0 | 1.0 |
| engine today [M] | 4,273 | 20.5 | 3.5 | 1.4 |
| Concise add-on [M in the exam, not in jobs] | 2,385 | 20.5 | 1.9 | 2.6 |
| half of the waste out [G] | 1,645 | 20.5 | 1.3 | 3.8 |
| engine at 30 [goal] | 1,645 | 30 | 0.9 | 5.5 |
| engine at 60 [no way known] | 1,645 | 60 | 0.5 | 11 |

15 times is not in sight for time alone; 4 to 6 times is a sensible goal. "15 times more jobs solved" is impossible once more than 1 in 15 is solved. Honest measure: **jobs solved per hour**, same jobs, before and after.

## Built today
- `lab/by_hand.py` -> two changes that compete in 31b against the current harness (not in the app): **answer-once** (after the check the word FINE is enough, the first answer counts) and **evidence-first** (don't work out the solution before the failing test is on the screen). 5 tests.
- 29a now also prints the word meter for 28b's recordings (40 jobs, today's Muse).
- Fixed: `loop.py` took the Linux-only job.py on Windows since today's change to it; Kaggle was not affected.

## Papers (summaries and results read, not every detail)
| Idea | Result there | For us |
|---|---|---|
| ETA 2611.23239: stop thinking once a side branch is sure of the next tool call and its result is there | 1.13 to 1.33 times faster, 24% fewer words, Qwen3-32B | side branch costs time on our chip; look at it if 28b shows long thinking after the decision |
| SPORK 2607.03333: start the tool while still thinking | 1.06 to 1.2 times | our tools take almost no time: no |
| RACE 2610.12061 and HERO 2609.38885: train when not to think | RACE 32 to 80% fewer thinking words (not coding); HERO Qwen3.5-35B 57.2 -> 60.6 with 2.7 instead of 2.9 M words | goes with 30b/30c: among right runs prefer the shorter one, only after the first training works |
| Observation masking 2508.21433: cut old results instead of summaries | more than half the cost, as good as summaries | the harness does this already (`forget`) |
| SWE-AGILE 2604.11716: keep new thinking, shrink old | helps 7B to 8B models after training | later |
| SHarP 2610.04178: switch parts of the harness off one by one, drop what does not help | cheaper, sometimes dearer | the loop can test this: next changes for `extra` |
| Harness effect 2607.06906 | same work, 38% fewer words, 44% less time over six models; Qwen 3.6 lost a little quality | realistic size of a harness gain |
| Long conversations 2606.29718 | four open models give up more often as the conversation grows, long before it is full | don't use the longest chat for one job; new chat for a new job |

## Memory
- Conversation memory is stored in 8 bits already. 4 bits would halve it, but it is small beside the 14.5 GB model, and Muse's far-seeing layers are only every fourth: no gain in speed, some risk. TurboQuant exists only in forks of llama.cpp.
- Bigger: melting the add-ons into the file (0.4 GB and about 9% speed), planned once after training.

## Engine: newest guessing helpers (read 27 Dec, in part)
- **D-Loop 2610.06011** [G]: the helper guesses a block, keeps the sure start and guesses the rest again with the same weights: 8.24 instead of 5.28 words per round, 5.24 instead of 3.98 times faster (against DFlash, not DFlash2). The usual training is not enough for it, so our helper cannot simply be looped; it would need training on Muse's own text.
- **xPress 2608.02438** [G]: a small extra part on a DFlash helper, about 30% more words per round and 1.3 times faster on an 8B model; needs training as well.
- **DSparse 2612.19852** [G]: for long conversations, up to 17.6% over DFlash2, measured with many users at once, trained from zero.
- Our helper is a DFlash2, which already has part of this, so expect less. Training the helper stays off the list while the credits are needed for Muse itself. If credits are left over: xPress-like part first (smallest).
