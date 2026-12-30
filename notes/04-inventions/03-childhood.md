# A childhood for Muse (the user's idea, 26 December)

**Idea in one sentence:** before the first task, Muse may explore a project freely for a while, without a goal, and writes down what it finds out; later tasks start with these notes.

## What others measured [S = read at the source]
- [S] MIT, "Is this machine playing?" ([2610.07130](https://arxiv.org/abs/2610.07130), October 2026): 13 agents (Claude Opus 4.7), 30 hours on a virtual island, no task. Afterwards against 13 identical newcomers: more than two towers 8 of 13 against 2 of 13; objects on the highest point 10.3 against 3.5; tallest tower no difference. The model did not change, everything sat in text notes. Erased note = lost skill. **False notes made agents worse.**
- [S] "Look Before You Leap" ([2605.16143](https://arxiv.org/abs/2605.16143), May 2026): five small open models (4B-8B) made later tasks slightly worse by exploring first (-0.7 to -2.2 points; they saw 19 to 31% of the world); Claude Opus 4.5 +8.6 (saw 90%). So the quality of exploring decides.
- [S] Fresh guide per task and training on own notes (see `reports/Fresh ideas for smarter Muse.md`) point the same way: short, local knowledge beats general advice.

## What is ours (untested)
1. **Proved notes:** every note = one sentence + one command + the output that proves it. The app runs the command again in a fresh copy of the project; what fails is deleted. This is aimed at the one failure both papers name.
2. **Explored by a list, not by mood:** the app counts which files, commands and options were touched and asks Muse to go on where nothing was touched (small models stop too early).
3. The way into the app already exists: `project_notes()` in `agent.py` reads `MUSE.md` (3,000 letters at most) at the start of every task.

## Test (marks fixed before any run)
- 12 invented small projects, made by a script with a seed: a command-line tool with 8 hidden house rules each (for example: the date is day first; an order must be locked before it is sent; one command reports success although it failed). README is honest but silent about them. 4 tasks each, judged by the final state = 48 tasks.
- Arms: no notes | free notes | proved notes. The same number of steps for exploring in both note arms. Tasks at the daily setting.
- **Passed:** proved notes solve at least 8 of 48 more than no notes (paired exact test p < .05) AND not fewer than free notes. Also report: words spent on childhood, words saved per task, after how many tasks it pays.
- **Dead:** no notes already solve 80% (then harder rules, once), or proved notes gain fewer than 4 tasks.
- Runs only in throw-away folders. In the app later: only on a copy of the project, without internet, and only when the user presses the button.

## Cost
About 12 x 40 steps of exploring + 3 x 48 tasks: roughly 250,000 to 400,000 words, that is 1 to 1.5 hours on two T4 cards or 2 to 3 hours on the laptop [estimate].

# Part 2: the childhood as training (the user's second idea, 26 December, after 09:00)
**The user's objection:** notes about one project are worth nothing in the next one. Right. So we do not train the notes, we train the SKILL: getting to know an unknown world, checking what one believes, recovering from an error. That moves on to every project.

## Evidence [S]
[2605.16143](https://arxiv.org/abs/2605.16143), Table 2, average of three text worlds, success at tasks:
| Model | trained on tasks only | trained on tasks + free exploring (5:1) | the same, and it may explore first |
|---|---|---|---|
| Qwen3-4B | 73.9 | 77.2 | 79.5 |
| Qwen2.5-7B | 68.4 | 70.9 | 73.1 |

- So the gain is there **even without exploring before the task**: that part is permanent. In failed runs of the trained model: repeated actions 63% -> 25%, recovery from an error 0% -> 20%.
- Limits: 4B and 7B models; tested in the same families of worlds they were trained in (plus changed variants); reward training of about 192 hours on H800 cards. We have about 25 A100 hours. Whether it carries over to real code is a GUESS.

## Our cheap way (own design, untested)
1. **School:** 150 invented worlds made by a script (command-line tools, small programs, data folders with hidden rules), in 5 families. Muse explores each one 4 times.
2. **Marks by a program, no model as judge:** share of hidden rules found; share of notes that prove true; tasks solved afterwards WITH these notes.
3. **Teaching material:** for every world only Muse's own best exploring (and its own best task runs where an error was noticed and repaired).
4. **Training:** the same small add-on as in notebook 25, repair practice and exploring mixed about 5 to 1. Long runs are cut into pieces that fit.
5. **Exam:** one of the 5 families is never seen in training.

**Marks, fixed now:** on the unseen family (a) at least 15 points more hidden rules found, (b) at least 5 points more tasks solved WITHOUT exploring first, (c) the general exam: no loss of more than 5 points. Only (b) proves the permanent gain the user wants. If (a) passes and (b) fails, the add-on is only useful together with exploring.

**Order:** part 1 first (no training). It shows how well Muse explores, and its runs are already the first teaching material. If Muse finds more than 80% of the rules untrained, there is nothing to train here.

## Where Muse stands (correction)
I had told the user (…). On Artificial Analysis' scale across time (Progress Index v1, page data read on 26 December): Muse Glimmer 1.5 xhigh 323, Claude Opus 4.5 with thinking 284, Claude Opus 5 medium 324, max 335. So Muse is above Opus 4.5 there. It says nothing about exploring, and it was measured on the full Muse, not on our 4-bit uncensored file.

**Added to the exam (26 December): made-up facts.** Artificial Analysis lists a made-up-facts rate of 34% for Muse Glimmer 1.5 and 18% for Mistral 5 Nano. So the exam also counts (d) the share of Muse's notes that prove false, and (e) questions about a world whose answer cannot be found there: the right reply is "not known". Mark: (d) and (e) must not get worse; a drop of a third or more counts as a second gain.
