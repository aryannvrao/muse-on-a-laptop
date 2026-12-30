# Muse improves itself without anyone (27 December, 21:29)
**Goal of the user:** a fully automatic loop on our small budget. **State:** the conductor is built and tested with an invented Muse (11 tests); it is not connected to Kaggle or Colab, and no real training round has been done yet.

## One round = about one week
1. **Practise** (Kaggle, free, 45 h a week = about 1,100 runs; much faster on Colab's G4 with vLLM if the test of 28 December passes): the best version and the newest one solve the same NEW terminal tasks side by side. These runs are practice material and test at once, so the test costs nothing extra.
2. **Judge** (no card): hidden checks of the tasks, paired by task. Keep the new version only at 80% certainty and at most 10% more words.
3. **Make a new version**, from the five wells in turn (next section). Trainings run on Colab's A100 (25 to 45 units [G]; 200 units a month = about 4) from all runs marked right or wrong, on top of the best version. Without units the loop goes on with the wells that need no card.
4. Every fourth kept version: **locked exam** against the very first Muse. If it is better with 95% certainty, the phone rings: "Install it?" Nothing enters the app without a yes.

## Correction of 28 December, 02:45: the loop needs tasks that are hard enough
- **Found:** Muse solves 57 of 60 terminal tasks of step 1 (33a and 33b so far). With that the loop stands still: nothing "at the edge" to learn from (rule: solved in 1 to 3 of 4 tries), and the judge cannot see a better Muse. Same ceiling in the exam (93% where both finished) and in the repair jobs (about 90%).
- **Aim by number instead of by trying:** contest problems carry an official difficulty. First measure Muse's height (difficulty where half is solved, training/ladder), then take practice problems within about 200 of it. Finding edge tasks by four tries each cost four runs per task and gave nearly none.
- **The two sides stay apart:** test part of open-r1/codeforces (168 problems, August 2024 to February 2025) only as exam; its train part (8,338 checkable problems, older) for practice.
- **What the ruler can show [invented Muse, power.py]:** 168 problems, one try per version: a real gain of 5 points is found in 35%, of 11 points in 88%. Four tries per version: 5 points in 89%. That is about 1,350 answers, 13 million words [G]: about an hour on the G4 if it writes 4,000 words a second, not possible on Kaggle's two T4.
- **Open:** contest problems are one kind of thinking. A gain there must also show in tool use and terminal work before it counts for the app. Old contests may be remembered, so only differences between versions count, not the height itself.
- **Next for terminal work:** harder tasks, by joining several jobs in one or from larger projects [not built].

## The spring: a loop that refills itself (27 December, 21:50; the user: (…), (…))
**The arithmetic.** Every source of gain is a well: each round takes a share of what is left, so one well alone runs dry. If one point gained opens R new points elsewhere, everything a closed loop can ever gain is *first water / (1 - R)*. R under 1 dries up, R over 1 is exponential. Water from outside keeps it going for ever: gain per round = inflow / (1 - R).

| Well | Card units | Refilled by |
|---|---|---|
| 1. Training on given tasks | yes | nothing, dries first |
| 2. Training on **harder tasks that Muse makes itself** | yes | every gain: a stronger Muse makes harder ones |
| 3. Changes to its own agent program (evolve.py) | no | every new version needs other help |
| 4. Add-ons of other people | no | the outside world |
| 5. **A newer open base model**, uncensored with our key, trained with our tasks and marks | yes | the outside world, every few months |

**Simulated (spring.py, invented worlds, 4,000 lives, gains in log-odds):**
- One well only: 0.73 after 26 rounds. Five in turn: 3.54, about five times as much.
- My clever rule (learn which well gives most) had to win by 20%. It lost by 7%: **mark missed, dropped.** Taking turns is as good as anything we can afford. A well that gave nothing twice rests for eight rounds; that helps a little when some wells are empty for ever (middle world 1.84 against 1.78) and costs 2% otherwise.
- Gain per half year in the middle world: closed, R = 0: 1.44, 0.35, 0.19, 0.16. Closed, R = 0.5: 2.00, 0.75, 0.43, 0.33. **With water from outside, R = 0.5: 3.02, 2.64, 2.52, 2.44.** So "for ever" comes from wells 4 and 5, not from the loop alone. With R = 0.9 and inflow it speeds up: 4.5, 6.6, 7.7, 9.1.

**What is known about R:** nothing for Muse. For well 2 without a stronger teacher the gains are small: Self-Play SWE-RL rebuilt on a 30B model went 27.7 -> 28.2 -> 28.6 -> 29.1 on SWE-bench Pro; with a stronger teacher choosing the tasks 31.7 (2611.23876). Meta's own +10.4 points took 512 graphics cards (2512.18552). R-Zero's own questions lost variety within 50 steps (2512.02472). My bet is an R well under 1.
**Rules for well 2:** keep a task only if Muse solves it in 1 to 3 of 4 tries; at least half of every practice stays human-made, because practice on own bugs alone made models worse on real ones (Anchored Self-Play, ICML 2026); tests decide, never Muse.
**We measure it instead of hoping:** growth() fits the gains of all rounds. With a first gain of 3 points and an error of 2 (60 lives each), a true speed-up of 20% a round is proven after 8 rounds in 93%, false alarms in at most 5%. A slow-down is hard to prove (48% after 16 rounds at 0.8), so "unproven" does not mean steady.

## The crowd test: many ideas in the same runs (27 December, 22:06; the user: (…))
**Idea.** A loop grows like an epidemic if every success brings more than one further success: *ideas we can afford to test per success x chance that one works*. On our budget testing is the bottleneck, not having ideas. So every practice run carries many small ideas, each switched on by lot in half of the tries of a task. All ideas share all runs: with 1,000 runs the error of one idea is 2.4 points whether 1 or 30 are tested; one after the other, 16 ideas have 9.6 each.
**Why it is allowed to mix them:** in a full test of all 32 combinations of five agent parts the single effects explained 92% (2605.05716). The same study warns that the best mix is never "everything on", so ideas stay on trial after they are kept.
**Simulated (rsi/crowd.py, attack_crowd.py, invented worlds, true gain in points after 8 rounds):**
- Mark 1 (twice the best other plan): met, 7.8 against 0.5. Attack with the strongest rival I could build (a knock-out race, its best setting chosen afterwards): 7.6 against 1.9, about **4 times** (8 times with a looser keep rule, chosen after seeing).
- Mark 2 (compounding: rounds 5 to 8 at least as good as 1 to 4): **missed**, 3.8 against 4.0. The gain is steady, not exponential.
- It fails with 300 runs a round (0.2) and when all effects are small (0.0). So it needs about 1,000 runs a round: a whole Kaggle week, or a few hours if the G4 test of 28 December passes.
- **When does it speed up?** Only if a smarter Muse also has better ideas. In the simulation about 0.05 points better ideas per point gained make it grow faster, 0.1 make it exponential until the ceiling. evolve.improvers() measures exactly that; unknown for Muse.
**Built:** ideas.py (nine small ideas, fair draw, judge; 8 tests). It rides along in 33a and 33b for free (error there about 3.5 points, so only big effects show). An idea counts as found only if it passes twice on new tasks. Ideas are written by the AI assistant this time; later Muse writes them.

## What it may gain (honest)
Published loops of this kind (2612.14864: 55 studies, 720 series): log-odds +0.23 / +0.30 / +0.33 / +0.36 after 1 / 2 / 3 / 4 or more rounds. If Muse solves half of the tasks, that is about **+6, +7, +8, +9 points on those tasks**. No speeding up in any study; the range for a single loop includes losses. New harder tasks may keep it going, that is our bet and not proven. "Exponential" is not supported by anything I found.

## Who starts the runs?
| Way | What it needs from the user, once | Open |
|---|---|---|
| **Kaggle's command line** ("kaggle kernels push" runs a notebook, two T4 selectable) | a Kaggle key that the user creates | not tried |
| **Colab's official command line** (A100, "colab run" gives the machine back at the end, "colab usage" shows units) | one Google sign-in | only Linux and macOS: on this laptop inside Docker (installed) or WSL |
| Kaggle's own schedule (daily, weekly) | one click per notebook | the menu is there for our graphics card notebooks too, but nobody confirms that such runs start |
| the AI assistant every few hours, as today | nothing | uses the weekly limit |
**Choice:** conductor on the laptop, woken every hour by Windows, first two ways. If the laptop is off, the loop waits and goes on later. Not in a Kaggle notebook: the Google sign-in would then lie on Kaggle.

## The brakes (conductor.py)
Stops and rings when: every well is empty; a run fails twice; a version gains over 15 points at once (look for a hole in the judge); the locked exam is 5 points under the start; tasks repeat; units would fall under 20; a locked file (judge, exam, rules, conductor) has changed. The conductor holds no intelligence: only fixed rules decide.
**Why the judge stays outside:** the user's video (bycloud, "The Fundamental Bottleneck of RSI") and its sources: a fast routine won 374x because the test used only positive numbers; agents that went on after their best attempt ended lower in 78% of the cases (2607.25886). So: keep the best, never the newest.

## The keep rule, tested (keep_rule.py, attack_keep_rule.py; invented world)
- Mark written before: free test at least 0.3 better than a strict one (95%, own test runs) after 12 weeks, and below the start in at most 5% of the lives where training is worth nothing.
- First run: both met. **Attack: my luck per training was taken from the spread between studies (0.3), so the loop "grew" by picking lucky trainings even where training was worth nothing.** With a spread of 0.1: first half met (+2.05 against +0.26), second half **missed** (16% below the start).
- So 80% certainty instead of "better on average": gives up a fifth of the growth where training works (+1.66), and where every training harms a little it stays at -0.01 instead of -0.17 (always taking the newest: -1.11).
- A strict 95% rule keeps almost nothing and wastes the loop. Two trainings a round would help more (+0.91 against +0.62 as published), if units allow.

## Order (each step only if the one before worked)
1. 33a/33b: which add-ons to start from. 2. **One round by hand** (practice, training, judge): the first real proof; stop here if it is under +2 points. 3. The user creates the two keys, I connect the conductor, one round under my eyes. 4. Four rounds alone. 5. Wells 2 to 5 one after the other, each first by hand. Muse changing its own agent program (evolve.py) is first replayed on old recordings (as Dream-RSI 2609.14858 does), then on new jobs.

## Where we stand and what comes next (28 December, 05:50, after going through all notes)
**Update 29 December:** 2a done, both marks missed (115 right answers of 150, 13 useful problems of 35). 2b built and proven on a cheap card (check 48), valid small test 43d: +17.3 points by finishing sooner. 2c open: notebook 47 waits for a card. Colab's command line works from Windows, the user has signed in. 166.9 units left. Ledger: `ledger.jsonl`. The table below is the state of 28 December.
| Step | State |
|---|---|
| 1. Harder test (ladder) | built, proven, used once: LongHorizon +3.5 points (-3.5 to +12.3), not proven |
| 2a. Round by hand: practice | running on the A100 until about 06:45 |
| 2b. Training (notebook 25) | to build: from marked whole runs, right AND failed ones, rate 1e-5, on top of the installed add-ons, Colab A100, 25 to 45 units [G] |
| 2c. Judge on the ladder | stop the loop if under +2 points; a gain of 5 needs four tries per version to be seen |
| 3. Ladder with the user's own uncensored Muse | after 2c, the same questions |
| 4. Security library, fixed cards first | build after the exam; growing part only if it passes |
| 5. Browser and harness training, childhood | after the first training has worked |
| 6. Two keys from the user, loop runs alone | only after 2c has passed |
| Beside it | G4 speed test (notebook 34, about 14 units); 33a ends by about 09:10 |

**What the ladder changes:** Muse hardly gives wrong programs, it runs out of words. So the training must teach the shorter way to the right answer. Failed tries that were only cut off say little about WHICH step was wrong: weigh them less than finished wrong ones, or use the shorter of two right tries. Decide after learn.py has shown the numbers.
**Units:** about 173 left after this session. Training 25 to 45, judging 10 to 40, G4 test 14: enough for one full round, not for two.

## The foundation (the user's decision, 28 December, about 06:05)
"That's the plan just make sure you build the foundation well enough that when the time comes we will reach fully automated rsi but we shouldn't give up on our model itself right now."
**So two tracks, Muse first:** (A) make this Muse better now, by hand, round by round; (B) everything built for A must also run without a hand and with another model. No change of the base model without the user's yes.

| Part of the foundation | State | Done when |
|---|---|---|
| Test that cannot be learnt by heart | ladder: contests of the exam never enter practice (tested) | a second kind of exam (terminal work, hard enough) stands beside it |
| Practice, marked by tests | first round running | 2a's marks met |
| Training as one command | `training/one/` passed its four marks with a small foreign model (28 December); the check with Muse's own library waits | notebook 25 runs from data to add-on without a click |
| Judge and keep rule | built, 11 tests, only with an invented Muse | used on one real pair of versions |
| Ledger: every idea, change, result, also the failed ones | conductor writes it | filled by hand from round 1 on: later it is the material for "Muse as AI scientist" |
| Way back | every version kept, best one stays | tried once for real |
| Starts by itself | script built and tested with an invented tool (`training/rsi/colab_run.py`); **missing: the user's one sign-in** and one real run | after a round with a gain of 2 points |
| Another model fits in | checked in the code today: tests, practice, judge and conductor name no model; one setting is Muse's own (thinking level). Muse's own: add-ons, laptop engine, the vLLM repair | a small second model has run once through practice and judge |

**Order:** notebook 25 is built from the start as one command that reads a settings file (model, data, marks), because the loop will call exactly that later.

**All ideas waiting for a test, with marks:** test-queue.md.
