# All 75 experiments

Every idea that was tested or simulated, the dead ones included. This page is made by a script from the project's ledger, one line per idea.

**How to read it.** *Works*: passed a mark that was written down before the test. *Small test*: passed, but with few questions, with recorded answers or on a small model. *Open*: no verdict, usually because the exam was too small to tell. *Dead*: missed its mark or did harm. "Tested on" says whether it was the real model (Muse), a small stand-in model, recorded runs, a simulation, or only data.

The groups were made after the results were known. So the pattern below is something to plan with, not a proof.

| What the idea relies on | Tested | Works | Small test | Open | Dead |
|---|---|---|---|---|---|
| An outside check decides | 7 | 1 | 3 | 2 | 1 |
| The engine and its memory | 13 | 6 | 0 | 0 | 7 |
| Training and its material | 15 | 2 | 3 | 4 | 6 |
| Instructions, notes and the program around the model | 15 | 3 | 0 | 5 | 7 |
| Layers changed without training | 7 | 1 | 0 | 0 | 6 |
| The model's own opinion or an inner signal decides | 13 | 0 | 0 | 1 | 12 |
| More tries of the same model | 5 | 0 | 0 | 4 | 1 |

**What the table says:** ideas work when something outside the model decides (a test, a program, a contradiction, a finished or unfinished answer). Ideas in which the model judges itself failed almost without exception.

## An outside check decides

| Idea | Result | Verdict | Aim | Tested on |
|---|---|---|---|---|
| showing the real error message | 38 -> 56% of failed tasks repaired | Works | catching | Muse |
| old program as judge, inputs written by Muse | 49 of 49 planted slips, 0 of 24 false alarms; 67% of real human mistakes | Small test | catching | Muse |
| second look at contradictions | 3 of 3 repaired, 0 of 20 spoiled (three different questions) | Small test | catching | Muse |
| last call before the limit | 28 -> about 74% of the practice puzzles | Small test | finishing | small model |
| race of four thoughts | recorded, without last call: 67.3 -> 77.9%; fresh problems with the last call on both sides (30 December, 29 problems, 3,000 words): first of two +3.7 (+0.3 to +7.8), first of four +2.6 (-3.4 to +8.6); the mark of +4 is not met | Open | finishing | Muse |
| browse only when unsure: the chance of the answer decides whether something is looked up (52) | waits for a free laptop; 1,000 questions, marks fixed 29 December 17:20 | Open | other | Muse |
| workbench (experiments between short rounds) | 67.5 against 68.1% | Dead | thinking | Muse |

## The engine and its memory

| Idea | Result | Verdict | Aim | Tested on |
|---|---|---|---|---|
| faster reading (engine v25) | chat of 57,000 words: 56 -> 112 words read a second | Works | speed | Muse |
| spelling memory for names | 73 instead of 22 of 88 weak spots right | Works | other | Muse |
| cutting a text out of the memory | 28 of 29 other answers unchanged | Works | speed | Muse |
| longest chat 262,144 | 5 of 5 hidden facts found up to 35,000 words | Works | other | Muse |
| open book (folder read beforehand) | 23 of 24 right, 30 instead of 91 s | Works | speed | Muse |
| four lanes at once | 2.20 times the words of one lane | Works | speed | Muse |
| leftover guesses instead of the helper | 1 to 16% fewer words a second | Dead | speed | recorded runs |
| shorter word list for the helper | covers only 92 to 96% | Dead | speed | recorded runs |
| 64 instead of 16 guesses a round | only 16% more words | Dead | speed | recorded runs |
| 3-bit file | only 3% less time a round | Dead | speed | Muse |
| engine patch 01 | missed its mark (24 December) | Dead | speed | Muse |
| another guessing helper (UBTree) | 4.30 against 4.27 words a round | Dead | speed | Muse |
| joining separately read texts | the far layers mix the texts up | Dead | speed | Muse |

## Training and its material

| Idea | Result | Verdict | Aim | Tested on |
|---|---|---|---|---|
| Concise add-on | about half the words; where both finished 93.9 and 93.4% | Works | speed | Muse |
| tools add-on | right tool use 69 -> 88% | Works | tools | Muse |
| our own lessons (43d) | +17.3 (+7.2 to +26.6), right among finished 96 -> 97% | Small test | finishing | small model |
| does training add thinking beyond the last call? (43f, same reader) | with the last call 71.6 -> 74.3%, +2.7 (-2.2 to +7.6); stopped at word 800: 61.8 -> 63.5%, +1.7 (-5.1 to +8.6); without +17.2 both times: it is handing in | Small test | finishing | small model |
| look things up: two lines in the prompt, and security advisories, NVD, OWASP and Microsoft Learn as sources | 30 questions on facts and security: +13.3 points (-3.3 to +30.0), the mark was +15. Security 11 -> 14 of 14 right, 7.5 -> 1 look-ups, 235 -> 69 s. Rare facts 6 -> 7 of 16, because the search does not find the page. No needless look-up on 8 easy questions | Small test | tools | Muse |
| LongHorizon add-on | contest +3.5 (-3.5 to +12.3), terminal 0.0 (-5 to +5) | Open | thinking | Muse |
| the real Muse trained on the laptop, layer by layer from its 4-bit file (home school) | 35 words a second with 6.3 GB, same chances as the engine (at most .001 apart). First night (30 December): 80 thoughts, 35 steps, 95 minutes: no gain to be seen on held-back problems (t = -1.65, better on 3 of 9), no harm either (+.006 per word). The repair for the chip was not in force in that lesson, but the error did not strike: its readings agreed with the independent engine to .001, while the broken test 53 was off by up to 1.000. So the verdict counts | Open | thinking | Muse |
| the rounds: practise, take in something new, learn in two ways, keep the better one, go on | built and tested with an invented learner, not run yet | Open | thinking | small model |
| the real Muse writes, learns and sits exams on ONE rented TPU chip, straight from the uncensored 4-bit file | code equal to the home trainer with four real layers and to itself in full precision; never run on a TPU: the first request (31 December 09:31) was cut off after 120 seconds by Google's own tool | Open | thinking | Muse |
| Coder393 | 15% fewer words instead of the promised 37 | Dead | speed | Muse |
| partial marks | -7 to +4% signal, needed +25% | Dead | thinking | simulation |
| learning the strengths of add-ons | +0.2 to +2.3 | Dead | thinking | simulation |
| difficulty map from other models' marks | most middle tasks broken or too easy | Dead | thinking | data only |
| cutting wrong turns out of right thoughts | 0 wrong turns in the middle | Dead | speed | recorded runs |
| "find the difference" as lessons | 682 pairs, needed 2,000 | Dead | catching | data only |

## Instructions, notes and the program around the model

| Idea | Result | Verdict | Aim | Tested on |
|---|---|---|---|---|
| sentence "think efficiently" | 24 of 24 with 27% fewer words | Works | speed | Muse |
| turning the thinking level down in a chat | 650 instead of 1,069 words | Works | speed | Muse |
| own agent program against mini-swe-agent | solves the same (67 and 69 of 80), about 32% less time | Works | speed | Muse |
| rule "end check" | 9% later, nothing solved more | Open | thinking | Muse |
| rule "evidence first" | +1.6, above 0 in 77% | Open | thinking | Muse |
| rule "second check" | +1.5, above 0 in 70% | Open | thinking | Muse |
| rule "small steps" | within noise | Open | thinking | Muse |
| rule "other way" | within noise | Open | thinking | Muse |
| turning the thinking level up in a chat | 378 instead of 354 words | Dead | thinking | Muse |
| rule "real use" | -1.7 points | Dead | thinking | Muse |
| rule "tests after a change" | -1.8 points (-4.4 to 0.0) | Dead | thinking | Muse |
| rule "examiner's list" | 14% later | Dead | thinking | Muse |
| notes about a folder | 12% less time, needed 25% | Dead | speed | Muse |
| looking up explanations by words | fitting in 10 to 15%, needed 30% | Dead | thinking | recorded runs |
| a push to write a program after 600 words of thinking | 30 problems: one thought alone 60.0% right, pushed 43.3% (-16.7; -34.2 to +1.7) with a third of the words. The app as it is, first program only: 53.3%. A lower limit, because Muse may normally go on after the first program | Dead | finishing | Muse |

## Layers changed without training

| Idea | Result | Verdict | Aim | Tested on |
|---|---|---|---|---|
| taking out the uncensoring direction ("key") | refusals of the original 3-bit file -11.4 -> -14.8 (ours -16.1) | Works | other | Muse |
| removing layers | -.043 on average for one layer | Dead | speed | Muse |
| all layers twice, with thinking | 111 -> 93 of 384 | Dead | thinking | Muse |
| adding up single loops that helped | 116 combinations, match -.17 | Dead | thinking | Muse |
| second look only at hard words (T2) | no signal to steer it | Dead | thinking | Muse |
| louder layers | without thinking 65 -> 74 of 300 (looped 79); never shown with thinking | Dead | thinking | Muse |
| steering | 25 of 30 normal, 25 or 26 with nine changes, without thinking | Dead | thinking | Muse |

## The model's own opinion or an inner signal decides

| Idea | Result | Verdict | Aim | Tested on |
|---|---|---|---|---|
| mind reader with the real Muse (50) | waits for a free laptop or a card | Open | thinking | Muse |
| early bell (stop after equal answers) | 39% fewer words, loses 3 of 22 | Dead | speed | Muse |
| thermometer on real code | 15 of 22 pairs, 25% false alarms (26 of 26 on textbook pairs) | Dead | catching | Muse |
| guard dog against planted orders | 29% caught at 2.5% false alarms | Dead | catching | Muse |
| form that fills itself | 3 and 5 of 24, needed 12 | Dead | speed | Muse |
| contrast dye | 19 of 26, needed 21 | Dead | catching | Muse |
| silent proofreader on real holes | .57 (.94 on planted ones) | Dead | catching | Muse |
| silent proofreader on Muse's own programs | 0 of 25 repairs were a single word | Dead | catching | Muse |
| empty chairs (marking missing checks) | helps in at most 7 of 22 real holes | Dead | catching | Muse |
| second Muse as judge of the first | 42% false alarms | Dead | catching | recorded runs |
| mind reader: one thought stops as soon as it is sure (49) | -32 points for 62% less time; sure readings right in 81%, needed 85% | Dead | speed | small model |
| mind reader: two thoughts stop when they agree (49) | -9.0 points (-13.9 to -4.2) for 26% less time | Dead | thinking | small model |
| a dial (chance of the own answer) that shows on facts what Muse does not know (test 52) | 1,000 questions: right 6.3%; at 60 to 90% sure only 24% right; the limit chosen on the other half silences everything | Dead | thinking | Muse |

## More tries of the same model

| Idea | Result | Verdict | Aim | Tested on |
|---|---|---|---|---|
| three tries, most common behaviour | +2.9 (0 to 7.2) | Open | catching | recorded runs |
| relay (handover to a fresh try) | 5 against 4 of 27 | Open | finishing | Muse |
| four thoughts that hear each other | secret test 7 of 8 (deaf 0 of 8); maths test at 3 of 8 pairs | Open | thinking | Muse |
| a second, fresh try only after an unsure end (judged from 50) | small model, looked at afterwards: +1.7 points for 9% more time | Open | thinking | Muse |
| four tries and a picking rule | +4.7 points (+0.5 to +9.0), needed 8 | Dead | catching | Muse |
