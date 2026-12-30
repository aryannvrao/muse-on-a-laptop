# HOME SCHOOL (round 14, 29 December, written 18:38, before the first measurement)

**The user: (…)** The impossible part so far: training a model of 27.85 billion numbers needs a big rented card, and Google gives one in about 1 of 60 asks. The laptop has 32 GB for everything, Muse alone fills 15 of them.

**The idea.** Nobody needs the whole Muse at once. A layer is read from the file on the disk (257 MB), unpacked on the graphics chip (1.07 GB), computed for all texts of the step, thrown away. Only what goes INTO each layer is kept (13 KB per word and layer). Then the same backwards, layer 52 to layer 1. The teacher is the very 4-bit file that answers at home, so what is learned fits exactly.

**What it would give [C, to be measured].** One word costs 3 x 2 x 27.85 = 167 thousand million sums. The chip's paper value is about 38 million million a second; a real 5 to 15 would give 30 to 90 words a second, so 0.9 to 2.6 million words in a night of 8 hours = 300 to 860 thoughts of 3,000 words. The big run 47w plans 34 to 50 in its hour on a rented A100. On Kaggle's two free T4 cards (45 hours a week, from Saturday) the same program would give several times the laptop's speed, although Muse does not fit on such a card.

**Known relatives:** keeping only layer inputs is ordinary gradient checkpointing; running a too large model layer by layer from the disk is known for answering (FlexGen, AirLLM). For learning from the 4-bit file of an answering engine on a laptop chip I have not looked yet; say "not searched", not "new".

**Marks, fixed before measuring**
1. RIGHT: the 60 recorded words of the real engine: mean log chance within .02 of -2.301 and at most .03 difference per word.
2. FAST ENOUGH: at least 25 words a second for a whole learning step (forwards, loss, back) with the real Muse. Under 8: dead for the laptop.
3. SMALL: at most 10 GB of graphics memory with 4,096 words in one step.
4. LEARNS: a first small add-on makes held-back right thoughts likelier, and the real engine, with that add-on, gives the same chances as the trainer (.03 per word).
Only 1 to 4 say that home training works. Whether it makes Muse smarter is a question for an exam afterwards.

## Measured (29 December, 18:42 to 18:50, real Muse, laptop) [M]
| Mark | Result |
|---|---|
| 1 RIGHT | passed: the 60 words -2.298 against -2.301, .02 per word. Three whole texts (3,805 words): -1.669/-1.666, -1.403/-1.410, -1.142/-1.144, .02 to .04 per word |
| 2 FAST ENOUGH | passed: 3,862 words in 39 + 71 seconds = **35 words a second**. Reading alone 107 |
| 3 SMALL | passed: 6.3 GB at the most |
| 4 LEARNS | open, first school night 29/30 December |

- The chip really does 18 to 19 million million sums a second (16-bit), half of its paper value.
- 19:35, with a small model: nine tenths of the time went into building new programs for every new text length. Texts are now filled up to a few fixed lengths. Muse should gain from it too; not measured yet.
- Per layer 170 ms go into unpacking and copying. More words in one step cost no extra unpacking, so a full step (8,000 words) should be faster per word.
- **Also new: the laptop as a test bench.** The same trainer teaches a small Qwen3 (test 53). Writing with 48 lanes: 270 to 380 words a second, more than a free T4 gave us (180 to 198).
