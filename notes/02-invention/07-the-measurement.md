> Unfinished draft of 13:02. The valid short version is the list in `handover.md`.

# 2. The measurement for Kaggle: harder tasks first

25 December, 13:05 (working state). Marks: [M] measured here, [S] source with link, [W] worked out, [G] guess.

**In short: 1.6 graphics hours out of Saturday's reserve, never out of the plan itself. Three numbers on about 180 harder tasks: how often Muse fails, how much a real error message helps there, and how often it fails when it thinks. Two kinds of extra knowledge from the first idea are dropped before they cost anything.**

## What is measured, and what not

| Extra knowledge | Measured? | Why |
|---|---|---|
| Real error message (input, own result, wanted result) | **yes** | helps on easy tasks (+23 on 15 failed tasks). Decides whether repair rounds are worth it on hard tasks, in the app and as training rounds with reward from tests |
| A right solution | no | for thinking models harmful as a teacher (all five got worse, [2607.05184](https://arxiv.org/html/2607.05184)), and it says nothing about new tasks |
| Own solved tasks as examples | no | one example of a similar solved task cost Qwen3 and other thinking models 6 to 16 points in mathematics, three cost up to 35 ([2509.23196](https://arxiv.org/html/2509.23196v1)); code was not tested. What helped there (+7 to +10): first draw a lesson from the example, then solve without seeing it |
| General lesson drawn from failures on OTHER tasks | only as an add-on, +0.8 h | the only kind that can carry over to new tasks. But with 180 tasks only an effect above about 10 points would be seen; the one comparable test had +2 with hints in view and +5.6 through training on answers made with them (14B, household tasks, [2510.01375](https://arxiv.org/html/2510.01375)) |
| Varied inputs with right results | no | needs a right program first; for changed code the old one is there and Muse sees it anyway |

(Notes for step 3, saved 13:05, not yet written out: published reward learning with tests carries over to new tasks +2.6 to +4.9 points after 200 steps x 256 tries [S 2610.18613]; with real messages inside the training Llama 3.1 8B went from 10.5 to 16.0, without them only to 10.9 [S 2410.02089, RLEF], but with 12 million tries. Bottleneck here is WRITING the tries: 36 million words per published-size run = 127 hours on two T4. Supply idea: human wrong submissions from open-r1/codeforces-submissions = real mistakes in any number, with official tests.)
