# Smarter and faster: training ideas for Muse (24 December 2026)

A word costs the same time whether it is useful or not. On this laptop Muse writes 10 to 26 tokens a second, so the cheapest way to make it faster is to teach it to need fewer of them, and to be right the first time. That is why most ideas here help both goals.

Marks: **[P]** a paper measured it on other models, **[M]** measured on this Muse, **[I]** my own idea, not tested.

## Order of work

| | Idea | Smarter | Faster | State |
|---|---|---|---|---|
| 1 | Short and right beats long and wrong | a little | up to 2 times fewer words | built, waits for GPU time |
| 2 | Hard and tricky security practice | yes | no | running on Kaggle |
| 3 | No hints in the training data | yes | no | built |
| 4 | Twins: the same program with and without the mistake | yes | no | built, for the next practice run |
| 5 | Learn from the useful steps only | yes | a little | needs the repair-job recordings |
| 6 | Train the guessing helper on Muse's own answers | no | yes | after 1 and 2 |
| 7 | Seconds, not words | no | yes | small test first |
| 8 | The laptop as a night school | yes | no | needs your OK |
| 9 | Learn from the test's own error message | yes | shorter answers too | cheap test first, then on Kaggle |
| 10 | Skill vectors: a tiny add-on per skill | yes | costs no time | after 9, same data |
| 11 | Predict the gain before paying for it | saves GPU hours | | part of 9 |

## 1. Short and right beats long and wrong
Muse answers the same question several times. It then sees two of its own answers side by side and learns to prefer the shorter right one.
- **Evidence [P]:** with about 400 such pairs, a 7B model wrote 54% less and lost 2.0 points on average; a 1.5B model wrote 57% less and gained 0.5 ([LCPO](https://arxiv.org/html/2508.10164)). Another method, which trains a model on its own concise answers, cut 35 to 59%, with results on hard maths going both up and down ([CRISP](https://arxiv.org/html/2603.05433v5)).
- **Muse [M]:** one sentence asking for efficient thinking already saves 27% on 24 puzzles and all 24 stayed right. So Muse has words to spare.
- **What I changed:** the paper only uses easy questions, where all answers are right. I add pairs of a right and a wrong answer, so Muse is pulled towards being right and not only towards being short.
- **Risk:** hard questions need long thinking. The training stops early, and the exam afterwards includes hard questions. If Muse loses there, this stage is dropped. The first stage is saved separately.

## 2. Hard and tricky security practice
Muse hides mistakes in its own small programs, better and better, and has to find them again. Some sound programs only look dangerous.
- **Evidence [P]:** in a study on finding security flaws, ordinary training doubled the score of a 4B model (7.5 to 15.0), a second stage with pairs brought 16.9, and full reinforcement learning 21.1. Leaving out the hardest and easiest examples cost about 15% of the result ([From SFT to RL](https://arxiv.org/html/2602.14012)). So hard cases belong in the training, and stage 1 followed by pairs is the right order for our small budget.

## 3. No hints in the training data
Up to 115 of the 455 training answers were only right after Muse got a hint.
- **Evidence [P]:** training on answers that were found with the solution in view often does not carry over to new questions ([MIT and IBM, October 2026](https://arxiv.org/abs/2610.18613)), and in the security study, picking right answers beat explaining given ones. These answers are now left out.

## 4. Twins [I, close to P]
The practice run saves both the sound program and the one with the mistake. In the next run Muse gets both, separately, and only a pair of right verdicts counts. This stops the easy trick of always crying "flaw". The same study found that keeping such twins together helped when hard examples were filtered out, and made no clear difference otherwise.

## 5. Learn from the useful steps only
A successful repair job contains detours. Training on all of it teaches the detours too.
- **Evidence [P]:** choosing the shortest steps that really moved the job forward brought a 32B model from 39.6% to 50.4% on real bug reports, compared with training on every successful run ([P2T](https://arxiv.org/html/2605.21996)). A similar method took a 30B model from 26.6% to 43.4% with 752 recordings, against 34.4% for plain training ([STITCH](https://arxiv.org/html/2604.00824v2)). Both had stronger teachers and far more computing power than we have.
- **For Muse:** the recordings from the Kaggle repair jobs, cut into windows of a few steps, so they fit into 4,000 tokens.

## 6. Train the guessing helper on Muse's own answers
The small helper guesses the next words, and Muse only checks them. Better guesses are pure speed: the text stays exactly the same.
- **Evidence [P]:** fitting a helper to a changed 7B model raised the accepted words per round from about 1.2 to 4.5 and more, with 68,000 examples ([EDA](https://arxiv.org/html/2603.09527v1)). We have about 2,000, so expect much less.
- **Warning from the same paper:** a helper fits worse after the main model was trained. So after stages 1 and 2 the speed has to be measured again, and the helper possibly refitted.

## 7. Seconds, not words [I]
Two right answers of the same length can take different time, because the helper guesses one of them more easily. Instead of the shortest right answer, choose the one the laptop writes fastest, and train on that. I found nobody who trains the big model towards its helper; everyone adapts the helper. First a small test: how much does the speed differ between right answers to the same question?

## 8. The laptop as a night school [I]
Kaggle gives 30 hours a week, your laptop is free every night. With 8 answers at once it writes about 35 tokens a second, so roughly 900 practice answers in 8 hours. Quiz and review questions are checked with an answer key, so no unknown code has to run on your laptop.

## 9. Learn from the test's own error message
Muse writes a program, the test fails, and Muse sees the message. Reading its own failed program again *with* the message in view, it knows better at which word it went wrong. That better opinion becomes the teacher for the Muse *without* the message. No outside teacher and no solution is needed.
- **Evidence [P]:** an 8B model went from 27.9% to 48.8% on new programming problems; ordinary reinforcement learning reached 41.2% and needed about four times as many attempts ([SDPO](https://arxiv.org/html/2601.20802v1)). In another subject the answers also became about three times shorter.
- **Against it [P]:** long training this way often collapses ([SRPO](https://arxiv.org/pdf/2604.02288)), and teachers that see the *solution* often don't carry over (idea 3). So: only error messages, few steps, exam before and after. Nobody I found has done it with a 4-bit 30B model on two small cards.

## 10. Skill vectors
Instead of changing millions of numbers, train one list of 6,656 numbers per layer that is simply added while Muse works.
- **Evidence [P]:** in maths, 245 thousand trained numbers came close to training all 14.7 billion ([bias-only adaptation](https://arxiv.org/pdf/2505.18706)); a newer study gets 42.9 against 43.8 for full training ([Small Vectors](https://arxiv.org/html/2509.06608)). Neither tested code. Ordinary add-ons closed the remaining gap, so they stay the main way.
- **For Muse:** the engine can already add such vectors, at almost no cost. One for security and one for maths could be switched per job, without two versions of Muse.

## 11. Predict the gain before paying for it
How much better does Muse get when it sees the error message, before any training? In one study this first gap predicted the later gain almost perfectly (fit .95 to .996 on 8B and 7B models, [law](https://arxiv.org/html/2605.30070)). So an hour of testing shows whether idea 9 deserves ten hours of training, and which kind of message works best.

## Can software get more out of the laptop itself?
Hardly [M]. While Muse works, the graphics chip runs at 2,292 of at most 2,350 MHz and the memory at its full 8,533 MT/s. Muse's routine reads about 83 GB/s; the chip can read 93 to 97. A tuning program could bring 15% at the very best.
- **Plugged in or not matters:** on battery, Windows is set to "best power efficiency" on this laptop.
- **Intel's memory slider** (Shared GPU Memory Override) lets the graphics chip use more than its default 57% of the memory. That allows longer chats, not faster ones, and needs a restart.
- **What really helps** is reading less per word (the 3-bit version) and guessing better. A new project for NVIDIA cards does the same two things for Muse, 1.7 to 2.1 times as fast as the standard program ([glimmer-turbo](https://github.com/NevermindNilas/glimmer-turbo)). Its tree of guesses is already in our engine in a simpler form.

## Which thinking level?
Nobody has published numbers per level for Muse 1.5; its makers recommend high or the highest for coding. For version 1.0 they did publish them [P]: high and highest are equal at agent jobs (76.0 and 75.3), and highest is slightly ahead at hard one-shot coding puzzles (66.8 against 64.1) with about 40% more words.

Measured on this laptop [M]:

| Setting | Bug hunt | 24 puzzles |
|---|---|---|
| Medium | 272 s, fixed | not measured |
| High | 434 s, fixed | 23 of 23 finished ones right, 1,075 words each |
| Highest | not finished after 540 s | 23 of 24 right, 1,137 words |
| **Highest + "Think efficiently: use only the reasoning needed to decide the next step."** | **381 s, fixed** | **24 of 24 right, 825 words** |

The app now uses the last one. One bug hunt per level is little evidence, so the coming repair jobs on Kaggle will use it too.

## Not worth it now
- **Reinforcement learning on 30B:** the strongest method in the papers, but it needs many long answers per step. Not possible with two T4 cards in 30 hours a week.
- **Letting Muse teach itself with the solution in view:** see idea 3.

## Sources
- [LCPO: pruning long chain-of-thought via small-scale preference optimization](https://arxiv.org/html/2508.10164)
- [CRISP: on-policy self-distillation for reasoning compression](https://arxiv.org/html/2603.05433v5)
- [From SFT to RL: post-training for vulnerability detection](https://arxiv.org/html/2602.14012)
- [Does self-distillation improve reasoning?](https://arxiv.org/abs/2610.18613)
- [One symptom, three levers: a review of on-policy self-distillation](https://arxiv.org/abs/2608.25936)
- [P2T: from patches to trajectories](https://arxiv.org/html/2605.21996)
- [STITCH: yet even less is even better](https://arxiv.org/html/2604.00824v2)
- [EDA: adapting draft models](https://arxiv.org/html/2603.09527v1)
- [SDPO: learning from the error message of the own failed answer](https://arxiv.org/html/2601.20802v1)
- [SRPO: why long training of that kind can collapse](https://arxiv.org/pdf/2604.02288)
- [Predicting the gain before training](https://arxiv.org/html/2605.30070)
- [Skill vectors: training only the bias terms](https://arxiv.org/pdf/2505.18706)
- [Small vectors, big effects](https://arxiv.org/html/2509.06608)
- [glimmer-turbo](https://github.com/NevermindNilas/glimmer-turbo)
- [Meta: Muse Glimmer 1.5](https://research.meta.ai/blog/muse-glimmer-1-5)

Most numbers from papers were read through a reading tool, partly from summaries of long pages, and none of them was measured on Muse.
