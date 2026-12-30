# New ideas for smarter Muse

23 December 2026. Web reading plus a look at result files you already had. No model or engine was started; no models or data sets were downloaded.

Labels on the numbers:

- **[M]** measured on this Muse, from your own files
- **[A]** authors' claim about another model; hardly any has been repeated by someone else
- **[G]** my own guess or calculation

## Tested on Muse the same evening [M]

| Part of LEGO memory | Result (six project files of 1,498 words, 40 questions) |
|---|---|
| **Cutting a text out** of the memory, without reading again | **Works.** 28 of 29 answers about the other files stayed as they were; questions that needed the removed file: 7 of 11 right before, 0 of 11 after. |
| **Plugging in** texts that were read separately | **Fails in this form.** One-text questions: 24 of 24 right when read in one go, 5 of 24 when plugged together (0 of 24 without the files). It keeps 20% of the lead; the limit for giving up was 85%. |

So cutting is being built into the engine, plugging in is not.

## In one minute

**The bet: the impatient twin.** At every step of a job, a second copy of Muse that shares all its notes tries to finish *right now*, and real tests say whether it could have. So Muse itself shows where it dawdles and where it rushes, and a tiny nudge then removes only the excess. In published tests on a 27B model, such nudges helped in ten of ten comparisons by about 4 points on average, and a second group has repeated the effect [A]. New here: no outside judge, only Muse and tests.

**Top three**

1. **The impatient twin**: for all agent jobs. One Kaggle run can kill it.
2. **LEGO memory**: for long jobs. Everything older than about 2,000 words is directly visible to only 13 of Muse's 52 layers, and those do not record *where* a word stood. So texts read earlier could be plugged in and old results pulled out without reading anything again. Six searches found nobody using this. A 30-minute test on the laptop can kill it.
3. **The puzzle book**: the turning points of Muse's own jobs, used as a quick exam for every engine trick and as training material. The twin produces it along the way.

**What none of this does.** The official index tests the published model in the testers' own setup, so software around Muse does not move that number. I found no route to 66. For your own agent jobs, +3 to +8 points for everything together would be a good result [G].

## Words used here

| Word | Meaning |
|---|---|
| word | a word piece ("token"), about ¾ of a real word |
| layer | one of the 52 processing steps every word goes through |
| inner state | the 6,656 numbers Muse carries for a word from layer to layer |
| notes | what the layers write down about each word read, so it need not be read again ("KV memory") |
| lane | one of several conversations the engine runs side by side |
| nudge | a fixed list of numbers added to the inner state to push behaviour ("steering vector") |
| detector | a tiny formula that reads the inner state, for example "this step looks lost" ("probe") |
| add-on | a small trainable patch on top of the model ("LoRA") |
| backward pass | a calculation that shows which small inner change would make a right answer more likely |
| unsure word | a spot where Muse spreads its chances over several possible next words |
| loop | a block of layers that runs twice |
| wiring | which layers run, how often and how strongly |
| guess tree | the words a small helper model guesses ahead; the big model checks many of them in one pass |
| points | percentage points |

Tests named below: **SWE-bench Verified** (repair 500 real software bugs), **Terminal-Bench 2** (jobs on the command line), **BrowseComp-Plus** (research questions needing many searches), **AIME** (contest maths).

## 1. What your own files already say [M]

| Finding | Numbers | So |
|---|---|---|
| Playing layers twice helps maths and dates, not code | normal → layers 3-8, 18, 20 twice, average chance given to the right answer: maths .391 → .513, dates .366 → .437, letters .259 → .287, ordering .427 → .420, **code .284 → .279** | switch the loop on by kind of job |
| Choosing between wirings is worth a lot, averaging them nothing | 300 questions: normal 62 right; normal plus six wirings with a perfect chooser 124; the six averaged 71 | invest in the referee (tests), not in mixing |
| But plain repeated tries are nearly as good | chance that one of six tries is right: normal Muse .787, mixed wirings .823; blind guessing on four choices already gives .822 | with only four choices, that exam cannot settle it |
| Reading is not the slow part of short jobs | two saved runs of one small repair job: about 7% of the time went into reading (calculated from the word counts) | LEGO memory pays only on long jobs |
| A hint that Muse dawdles | same two runs: everything needed was read by step 3 of 12 and step 2 of 9; tests passed at steps 7 and 5; the rest was checking, partly asked for by the agent program | two runs of one job: a hint, not proof |
| Long chats slow writing | 13.4 words/s with short text, 8.7 after 15,505 words, 7.9 after 24,687 (different texts, so rough) | pulling old text out is worth something |

The loop questions had one-word answers with thinking switched off. With thinking on, the picture may differ.

## 2. The seven ideas on your list

**1. Nudges that raise a skill**
- Evidence: the usual recipe (average state of good answers minus bad ones) recovers only 7% of what a trained add-on gains. A nudge from **one backward pass** over the model's own graded answers recovers a median of 50%: +13.9 points on average, better in all 45 pairs tried [A] ([RGS](https://arxiv.org/abs/2612.06690)). Trained nudges came close to full training, 42.6 against 46.0 from a start of 24.8 [A] ([paper](https://arxiv.org/abs/2509.06608)).
- Recipe: about 1,000 practice problems with four own answers each, tests as judge, one backward pass on Kaggle, result loaded as a nudge.
- Trap: part of the gain is only tidier answer format. Not tested on thinking models or compressed ones. [Too strong a dose](https://arxiv.org/abs/2607.09156) does damage.
- Verdict: do it, but not with "careful reviewer" style difference nudges. Those change manner, not ability.

**2. Search the web only when unsure**
- Evidence: for an 8B model, searching rescued 14.7% of answers and spoiled 13.2% [A] ([paper](https://arxiv.org/abs/2606.29959)). Another method kept accuracy (78.2 against 77.8) with 8% fewer searches [A] ([L-RAG](https://arxiv.org/abs/2601.06551)). See also [TARG](https://arxiv.org/abs/2511.09803).
- Recipe: let Muse give a short answer first, look at how likely it found its own answer, search only below a limit, read one passage.
- Verdict: saves time more than it adds points. Cheap, so fine.

**3. Overnight practice**
- Evidence: a 27B model that compared eight tries per job and kept lessons only from surprises went from 68.8 to 76.5 on SWE-bench Verified [A] ([Hippo](https://arxiv.org/abs/2610.24453)). Unchecked self-written skills cost 1.3 points, while hand-picked ones gained 16.4 [A] ([SkillsBench](https://arxiv.org/abs/2602.12670)). A nightly routine gained 3.6 to 4.5 points for about 400,000 words, one run only [A] ([SkillOpt-Sleep](https://microsoft.github.io/SkillOpt/docs/sleep/)).
- Recipe: one narrow lesson per night job, with "when it applies", kept only after a trial (idea G below).
- Trap: making harder problems for yourself works but is very expensive ([SOAR](https://arxiv.org/abs/2601.18778)).
- Verdict: yes, with trials.

**4. Loop layers only on unsure words, and layer surgery**
- Evidence: the first half **already exists**. [EGLR](https://arxiv.org/abs/2606.16620) replays a few of the last layers on the most unsure 5% of words for under 5% extra cost and gains 1.8 to 13.2 points on maths with voting; the authors say a code test gains too [A]. For another method, 34% of wrong answers became right under some layer program [A] ([PoLar](https://arxiv.org/abs/2606.06574)).
- Trap: loops trained into the model need 3 to 13 *billion* words ([LoopRes](https://arxiv.org/abs/2611.31094), [UpLoop](https://arxiv.org/abs/2610.25004)). Free Kaggle manages perhaps 5 to 10 million a week for a model this size [G]. I found nothing in favour of permanently removing layers from Muse.
- Verdict: maths and dates only. The open part is the chooser, not the loop.

**5. One copy plants a security flaw, another finds and repairs it**
- Evidence: a 7B code model trained by self-play wrote secure code at the first try in 75.8% of cases, against 57.0% after ordinary training [A] ([Tree-like Self-Play](https://arxiv.org/abs/2606.03489)).
- Trap: shown two versions, a strong code model chose correctly only about 55% of the time, while the silly rule "take the shorter one" reached 82% [A] ([paper](https://arxiv.org/abs/2602.17875)). Patches can pass all tests and [still be exploitable](https://aclanthology.org/2026.acl-long.707.pdf).
- Recipe: flawed and repaired version of equal length, comments removed, both orders, one third with no flaw at all.
- Verdict: yes. Use the pairs for ranking first, for training later.

**6. Learn from own runs that failed and then recovered**
- Evidence: a few hundred pairs "this step rather than that one" at the decisive moments lifted an 8B agent from 35.9 to 49.5 on a research test. With only the model's **own** alternatives, which is your rule, it was 42.7 [A] ([CSO](https://arxiv.org/abs/2602.03412)).
- Recipe: do not train on whole runs. Cut out the turning point with the last ~4,000 words before it and prove both steps by replaying (idea C below).
- Verdict: yes, strong.

**7. The stronger copy teaches the weaker one**
- Evidence: teachers rewarded for the pupil's success work in principle ([RLT](https://arxiv.org/abs/2506.08388)). A review finds that hints, plans and critiques carry over and final answers do not; thinking models can lose up to 17% (relative), and variety collapses [A] ([review](https://arxiv.org/abs/2608.25936)).
- Verdict: last in line. Cheap version: idea H below.

## 3. New ideas

### A. The impatient twin (the bet)

**Idea.** At each step of a job, a side lane that shares all notes must try to finish *right now*, and the tests say whether that worked. This marks every step as "dawdling" (the twin could already finish) or "rushing" (Muse edits although no quick finish works), and a small nudge then removes only the excess.

**Why it should work**
- Two groups tried such nudges on the same 27B model, in two forms: remove all of the excess, or half of it. All ten results beat the model without a nudge, by 1.9 to 7.0 points, 4.0 on average [A; average calculated by me].
  - First group: SWE-bench Verified 67.0 → 73.3 and Terminal-Bench 2 30.3 → 36.0 with the half form; 26% fewer steps with the full form; random nudges did nothing (66.4) ([TACT](https://arxiv.org/abs/2605.05980)).
  - Second group, own rebuild: 55.0 → 62.0 and 28.1 → 32.6 with the full form ([paper](https://arxiv.org/abs/2611.30405)).
- In 54.6% of 251 solved runs a short side branch could have finished earlier. Of 193 failed runs, 32 had held a right patch or had one within reach [A] ([Short Branching](https://arxiv.org/abs/2612.08921)).
- Muse shows a hint of the same habit (section 1) [M].

**Closest work and what is new.** TACT needed another company's model as judge, which your rules forbid for training, about 2,000 runs and about $600. Short Branching only diagnoses. [TrajEvolve](https://arxiv.org/abs/2610.28060) judges steps by deleting and replaying them. New: the marks come from Muse's own branches and real tests, and flow back into the same engine. One search for exactly this found nobody.

**Cost.** Memory: 73 MB per extra lane (formula in `engine.py`), because all earlier notes are shared. Time: four tries of 300 words take roughly 40 seconds on the laptop [G], so live use only while a command is running; the marking runs on Kaggle. The nudge itself costs nothing. Engine work: save and change the inner state at one word per step.

**Recipe**
- *Dawdling*: at least two of four quick finishes pass the tests, yet Muse goes on reading or thinking. *Rushing*: Muse edits, its edit fails, and no quick finish passes. Everything else counts as normal.
- Average the inner state at the last word of thinking for each group. The difference to "normal" gives the two directions.
- Nudge only at that word, only in about ten layers, and only what lies beyond the normal range. Try both forms, because the two groups disagree on which is better.

**Kill test, one Kaggle run.** 80 practice jobs, branching at up to 12 steps of each, four tries of at most 300 words. Kill it if fewer than 25% of solved runs could have finished earlier. Also kill it if a detector cannot tell the two kinds of step apart on unseen jobs once step number and length are removed (it should rank a dawdling step above a normal one at least 70% of the time; 50% is a coin toss). A second run compares nudge, no nudge and random nudge on 60 or more new jobs: at least 8% fewer steps, or stop.

**Expected gain [G].** +2 to +6 points on agent jobs; 45% confidence for +3 or more, 60% for clearly fewer steps. If the nudge fails, the marks still feed the puzzle book.

### B. LEGO memory

**Idea.** Muse's long-term notes carry no positions, so they can be handled like loose bricks. The engine plugs in the notes of a text read earlier, pulls out old results, jumps back to an earlier point, or hands one lane's findings to another, without reading again.

**Why it should work**
- The [Muse report](https://arxiv.org/abs/2610.24628) says the position code is used only in the short-sighted layers (window 2,048 words). The engine source says the same: `hparams.rope_pattern = hparams.is_swa_impl` in `muse.patch`, and in [llama.cpp](https://raw.githubusercontent.com/ggml-org/llama.cpp/master/src/llama-hparams.cpp) a layer uses positions only if that pattern is set [M]. [13 of the 52 layers](https://sebastianraschka.com/blog/2026/muse-glimmer-1-5-vs-qwen4.html) see far.
- The notes are tiny: about 7 KB per word. 10,000 words are 71 MB. Reading them takes 90 seconds; loading them from disk well under one second [G, calculated].
- **Pulling out:** old tool output removed from running memory without re-reading beat the usual "summarise when full" by 1.7 points on average at 27.7% lower cost [A] ([Cache Engineering](https://arxiv.org/abs/2610.28577)). "Summarise when full" is what Muse's agent program does today.
- **Jumping back:** an *untrained* 27B model that could branch, rewind and look into other branches reached 64.9% on BrowseComp-Plus, against 56.1% for one long chat and 36.8% for one 32,000-word chat [A] ([Octopus](https://arxiv.org/abs/2611.06956)). [AgentRewind](https://arxiv.org/abs/2608.14380) took GPT-5.4 from 62.2 to 87.8 on its authors' own long tasks. Without also undoing the *files* it fell to 43.9 [A].
- **Handing over:** a lane that reads another's notes this way kept 92.2% of the information and drifted off task in 2.7% of cases. With the text pasted in, it drifted in 57.9% [A] (Octopus, 4B model).

In short: the property is checked in the source code, the benefits are other people's numbers on other models, and that both come together on Muse is my guess.

**Closest work and what is new.** Others cut or glue memory in models whose far-seeing layers *do* carry positions, and most must rotate or repair ([HYPIC](https://arxiv.org/abs/2607.01299), [KV Packet](https://arxiv.org/abs/2604.13226), [APE](https://arxiv.org/abs/2502.05431), [SideQuest](https://arxiv.org/abs/2602.22603)). Muse's layer design is known from [Cohere](https://arxiv.org/abs/2501.18795) and [SWAN-GPT](https://arxiv.org/abs/2504.08719), but I found no one using it this way. New: one simple mechanism for all of it, on a laptop where reading is slow.

**Cost.** Memory: 71 MB per 10,000 words plugged in; stay within today's 32,000-word limit. Disk: 0.7 GB per 100,000 words. Work: about one day for pulling out and jumping back, two to three days for plugging in [G].

**Kill test, 30 minutes on the laptop** (it starts the engine, so ask the owner first; needs a small test build before, about half a day [G])
1. Take six project texts of about 2,000 words. Way 1: read them in one go. Way 2: read each alone behind the same start prompt, then plug the notes together. Way 3: no texts. End all three with the same unrelated 2,000-word text, so that the short-sighted layers see the same thing.
2. Ask 40 one-word questions, half answerable from one text, half needing two. Compare the chance given to the right answer.
3. Kill plugging-in if way 2 keeps less than 85% of way 1's lead over way 3 on one-text questions. If only the two-text questions fail, use it for reference books only.
4. Pull one text out of way 1. Answers about the other five must stay the same in at least 38 of 40.

**Expected gain [G].** Long jobs (over ~20,000 words): +2 to +6 points, 40% confidence for +3 or more. Short jobs and single questions: 0. I give pulling out an 85% chance of passing the test, plugging in 65%.

**For the engine builder**
- Removing a middle piece goes to both note stores in llama.cpp, so the core can already do it. The server's text comparison must learn to accept the hole. The ready-made `--cache-reuse` route is blocked when the two stores differ in size.
- Saving must cover only the far-seeing store; I saw no switch for that in the file I read.
- llama.cpp refuses jumps in word numbers. Number plugged-in words as if they stood right after the start prompt.
- Give every library text a title line, and read it behind the same start prompt.
- Saved notes contain the content of the files. Protect and delete them like the files.
- Remove tool output only. Removing old *thinking* cut one repair test from 41.0 to between 34.5 and 36.5 [A].
- Lines Muse must edit exactly should still be shown as text: exact recall from plugged-in notes was .61 against .76 for pasted text [A].

### C. The puzzle book

**Idea.** Like chess puzzles cut from real games: collect the turning points of Muse's own jobs, each with a good and a bad next step proven by replaying. Use them as a quick exam for every engine trick, and as short training examples that fit on Kaggle.

**Why it should work**
- As exam: how likely a model finds the decisive step, measured by reading only, ranked ten model versions almost like the full test (rank agreement .964, where 1 is perfect) [A] ([Before They Can Solve](https://arxiv.org/abs/2610.10478)).
- As fuel: CSO above (35.9 → 42.7 with own alternatives). Training on single deciding words raised Phi-4 from 47.3 to 53.6 on hard science questions [A] ([report](https://arxiv.org/abs/2412.08905)). The one-backward-pass nudge needs exactly this kind of graded material.

**Closest work and what is new.** The parts exist separately. New: branches make exam and fuel in one go. The backward pass can also be checked for free: it must predict your measured table of 52 left-out layers.

**Cost.** No laptop memory. As exam: 40 puzzles of 2,000 words are about 13 minutes of reading on the laptop; 200 need Kaggle. As fuel: writing and the backward pass for 500 problems take about 10 Kaggle hours [G, speeds assumed]. Work: about two days once the twin's branches exist [G].

**Kill test, one Kaggle run.** The exam must sort known variants correctly (normal above "layer 18 left out" above "layer 0 left out", high thinking above low; rank agreement at least .8). The nudge must beat a random one by 2 points on 200 unseen problems.

**Expected gain [G].** 70% that it works as an exam, which saves days of blind trying. 35–40% that it brings +3 points or more as fuel.

### D. Doubt seats

**Idea.** Checking eight words in one pass costs almost the same as checking one. At unsure words, use some of these seats for second opinions on the same word, for example Muse with a short piece of bad advice to lean away from, or with looped layers, and combine them with weights learned from its own checked answers.

**Why it should work.** A two-word "bad advice" prompt at only the most unsure words lifted AIME 2024 from 73.8 to 78.3 (8B) and from 79.6 to 84.6 (32B) for 12–16% more time [A] ([MTI](https://arxiv.org/abs/2510.13940)). [CCD](https://arxiv.org/abs/2602.18232) gained 1.7 to 5.0. Refusing the obvious word where the helper and the big model are both unsure but agree took a 32B model from 49.4 to 52.9 [A] ([EASD](https://arxiv.org/abs/2512.23765)).

**Closest work and what is new.** Those three, plus EGLR. New: all opinions in the same pass as the guess tree, with learned weights.

**Cost.** Almost no memory, a few percent of time, one to two days of engine work [G].

**Kill test, 30 minutes on the laptop.** Take 100 spots where a right and a wrong answer of Muse part ways. The second opinion must raise the good word in at least 60.

**Expected gain [G].** +2 to +4 on maths and science (50%); code 0 to +1 (25%). Nearly all evidence is maths.

### E. Eight wirings, one referee

**Idea.** Give every lane its own small change (a loop, a loop at half strength, a nudge), so eight slightly different Muses try the same job at the same time. The tests pick the winner, and a log learns which wiring suits which job.

**Why it might work.** With a perfect chooser your seven wirings got 124 of 300 right instead of 62 [M]. Giving every lane a different small change can still run at up to 91% of the normal speed [A] ([EGGROLL](https://arxiv.org/abs/2511.16652)).

**Against it.** Your own data give only 2–4 points more coverage than plain repeated tries, and nothing for code.

**Closest work and what is new.** PoLar and EGLR try programs one after another. New: all at once, with real tests as referee. For jobs without tests, a [careful scoring method](https://arxiv.org/abs/2607.05391) lifted Terminal-Bench 2 from 83.1 to 86.5 with five candidates [A].

**Cost.** Almost no memory; one to two days of engine work; time as for eight tries [G].

**Kill test, one Kaggle run.** 40 short code jobs, four plain tries against four wirings: at least 3 more solved, or stop.

**Expected gain [G].** 0 to +3; confidence 35%.

### F. Compare, don't ask

**Idea.** In a security review, Muse first writes a hardened version of a function and then answers "which of these two is safer?" in both orders, instead of "is this safe?". Where it clearly prefers the hardened one, the difference between the two is the finding.

**Why it might work.** Inside code models, "A is worse than B" is encoded clearly (87–88%), "A is bad" hardly [A] ([EMNLP Findings 2026](https://aclanthology.org/2026.findings-emnlp.1252/)). Detectors reached 61–67% where plain asking failed [A] ([ICML workshop](https://icml.cc/virtual/2026/78583)).

**Closest work and what is new.** [DuoSteer](https://arxiv.org/abs/2608.30025) steers writing (26.9% less vulnerable code). New: Muse makes its own comparison partner.

**Cost.** No memory; Muse writes one extra version per function; half a day of work [G].

**Kill test, about 20 minutes on the laptop.** 60 pairs of equal length, both orders: at least 60% right and 10 points better than single verdicts.

**Expected gain [G].** +5 to +10 on finding flaws; confidence 30–35%. The length trap (idea 5 above) is real.

### G. Night trials

**Idea.** Every lesson Muse writes must win a duel: the same job with and without it, in neighbouring lanes that share the same start, plus two similar jobs where it must do no harm. Losers are deleted.

**Why it should work.** In one study only 104 of 380 lessons survived such checks, and without them harmful updates rose from 3.6% to 10.6% [A] ([FGSE](https://arxiv.org/abs/2611.14326)). See also Hippo and SkillsBench above.

**Closest work and what is new.** Those. New: paired trials side by side from one shared start, so both sides see identical conditions.

**Cost.** 73 MB per extra lane; about 400,000 words a night, around 3 hours at 35 words/s; two days of work [G].

**Kill test, one Kaggle run.** 20 lessons, 40 jobs: checked lessons must solve at least 3 more than both "all lessons" and "no lessons".

**Expected gain [G].** +3 to +7 on recurring work, 0 on new kinds; confidence 50–55%.

### H. The damaged twin

**Idea.** Leave out layers 18 and 21 to get a weaker Muse for free. An explanation by the healthy Muse counts as good if reading it makes the weak one more likely to give the checked answer.

**Why it might work.** Your table shows both layers matter (−0.10 each) [M]; RLT above uses the same reward with a separate pupil.

**Closest work and what is new.** RLT. New: the pupil needs no memory and no second model.

**Cost.** No memory; reading only; one day of work [G].

**Kill test, 30 minutes on the laptop.** Explanations the weak twin prefers must help Muse on low thinking at least 5 points more than random ones.

**Expected gain [G].** Unclear; confidence 25%.

### Small extras
- **Tap on the shoulder:** when Muse repeats itself, one neutral message. In 20 stalled runs of a 27B model it raised finishing from 30% to 70% [A] ([small study, not reviewed](https://zenodo.org/records/20490286)).
- **Scar check:** removing refusals can cost ability; school-maths scores moved between −18.8 and +1.5 points depending on method [A] ([paper](https://arxiv.org/abs/2512.13655)). Compare original and uncensored Muse once on the same questions. If something was lost, heal it with an add-on trained on harmless tasks only. The model stays uncensored.
- **Rounding patch:** a small add-on that cancels compression errors can be calculated in minutes ([EoRA](https://arxiv.org/abs/2410.21271)). Little to win at your compression level.

## 4. Trying to break my own favourites

**The impatient twin**
- The two groups disagree on the better form: half gave +6.3 and +2.0, full gave +2.1 and +7.0 on the same test. Each result in the second paper is a single run. So the numbers are noisy: expect about +4, not +7.
- The first group's marks came from a strong outside judge; the second group does not say. Whether marks from quick finishes point the same way is the open risk, and the kill test aims at it.
- A small study (20 runs, see "Tap on the shoulder") found an inner nudge did *nothing* on wandering runs, while a plain message helped. This is direct counter-evidence.
- RGS says difference nudges hardly raise skill. TACT works perhaps because it corrects a *habit*. Both can be true; test both kinds.
- Your agent notes say small models stop too early. So the nudge must work both ways and only remove excess.
- Tests Muse can see may pass on a wrong fix. Never stop on them alone; keep the early fix on a shelf and go on checking.

**LEGO memory**
- *Separately read texts often fail when glued together.* True for ordinary models: .215 against .460 on one test (KV Packet), and 7 to 12 points lost in [another study](https://arxiv.org/abs/2605.15913) [A]. Two known causes, wrong positions and a false "beginning of everything" at each text's first word, should not hit Muse if every text is read behind the same start prompt. The third remains: the texts never saw each other. Another group also found that notes cut from one full reading are more faithful than notes from separate readings ([paper](https://arxiv.org/abs/2602.16284)). On the other hand, a repaired version on mixed-layer models lost only 1.7 points on average, and nothing on a 35B model [A] (HYPIC). That is what the kill test checks.
- *It saves time, not intelligence.* Fair for short jobs: my own check found reading is only about 7% of the time there [M].
- *It clearly beats what we have.* Not shown: pulling out beat summarising by only 1.7 points.
- *Looking into other branches helps.* Not shown: the untrained 27B scored 67.2 *without* that step and 64.9 with it [A]. The gain came from branching and rewinding, so build those first. Also, the single long chat in that comparison could not shorten itself. Our agent program can, so expect less than the 8.8 points in the paper.
- *Hiding old results is always free.* No: one thinking model fell from 40.4 to 36.4, while another rose from 23.0 to 24.6, within error [A] ([Complexity Trap](https://arxiv.org/abs/2508.21433)).

**The puzzle book**
- The .964 comes from only ten versions of related models. The backward-pass result is untested on thinking or compressed models.

**Dropped after checking**
- Hiding from Muse that a text is its own, so it judges more strictly: more errors flagged, [same final accuracy](https://arxiv.org/abs/2606.05976).
- Alarms that stop the agent: errors fell from 21% to 15%, but solved jobs fell from 49% to 44% ([paper](https://arxiv.org/abs/2609.05274)); [another](https://arxiv.org/abs/2602.03338) lost up to 26 points.
- Smarter word sampling ([power sampling](https://arxiv.org/abs/2610.08563)): the fixed form adds nothing on an already trained model (.492 → .494). An adaptive form with voting reached .549 [A]. It needs many tries per question, so it is parked, not dead.

## 5. What I could not check

- Whether plugging in works on Muse. No engine was started.
- Whether Muse really dawdles; two runs of one job are too few.
- Kaggle speed. I assumed about 80 words/s for all lanes together.
- Loops with thinking switched on.
- Nudges on a thinking model compressed to about 4 bits.
- Most paper tables were read through an automatic page summary, some only in part. I looked at the abstracts again for the headline numbers of TACT, Octopus, Cache Engineering, Short Branching and RGS; the detailed scores come from the tables.
- I found no independent repeat of MTI or Octopus. TACT has one, with a single run per result; its paper does not say who marked the steps.
- Whether few other local models share Muse's position-free far view. That is my knowledge, not a survey.

## 6. Also read

- **Agents:** [CATTS](https://arxiv.org/abs/2602.12276) (referee only where tries disagree: 42.4 → 47.9 on web jobs), [edit forecasts from the inner state](https://arxiv.org/abs/2607.05188), [detectors cannot pin down the failing step better than length alone](https://neurips.cc/virtual/2026/166022), [Steer, Don't Solve](https://arxiv.org/abs/2606.21811) (small critic, but trained on another company's answers, so not for us), [Self-Harness](https://arxiv.org/abs/2606.09498), [HarnessTax](https://arxiv.org/abs/2612.05657), [SWE-Replay](https://arxiv.org/abs/2601.22129)
- **Copying folders fast:** [BranchFS](https://arxiv.org/abs/2602.08199), [DeltaBox](https://arxiv.org/abs/2605.22781), [Shepherd](https://arxiv.org/abs/2605.10913)
- **Memory:** [Stratum](https://arxiv.org/abs/2610.36153), [whole project in view](https://arxiv.org/abs/2505.08120), [Cartridges](https://arxiv.org/abs/2506.06266), [Kamera](https://arxiv.org/abs/2606.23581), [Hogwild](https://arxiv.org/abs/2504.06261)
- **Loops and small changes:** [Evolving Loop Programs](https://arxiv.org/abs/2611.41108), [training-free loops](https://arxiv.org/abs/2605.23872), [evolution strategies](https://arxiv.org/abs/2509.24372), [their forgetting problem](https://arxiv.org/abs/2601.20861), [ESSA](https://arxiv.org/abs/2507.04453), [SPREAD](https://arxiv.org/abs/2511.08305), [STARS](https://arxiv.org/abs/2601.22010), [tool-call nudge](https://arxiv.org/abs/2602.04935), [Power-SMC](https://arxiv.org/abs/2602.10273), [one neuron against repetition](https://arxiv.org/abs/2606.13705), [compression repair](https://arxiv.org/abs/2610.08164)
- **Security, own errors, uncensoring:** [TOSSS](https://arxiv.org/abs/2603.10969), [blindness to own errors](https://arxiv.org/abs/2507.02778), [damage by uncensoring](https://arxiv.org/abs/2607.17427)
- **Muse itself:** [Meta's page](https://research.meta.ai/blog/muse-glimmer-1-5), [architecture notes](https://www.sebastianraschka.com/blog/2026/muse-glimmer-30b-architecture-notes.html)
- **Named in your plan, not read again by me:** [Hindsight Hint Distillation](https://arxiv.org/abs/2605.11556)

## 7. Order of work, ranking and the bet

**Order**
1. Kaggle run 1: the twin marks 80 jobs. This also fills the puzzle book. Every branch needs its own clean copy of folder and memory: leftovers of an abandoned branch changed behaviour in 25 of 63 cases [A] ([paper](https://arxiv.org/abs/2608.15939)).
2. Meanwhile on the laptop: the small test build and the 30-minute test for LEGO memory.
3. Kaggle run 2: nudge from the marks, against nudge from one backward pass, against random, against none.
4. Then whichever passed goes into the engine.

After any training step, check that Muse still answers as openly as before.

**Ranking**

| Rank | Idea | Gain on your own tests [G] | Confidence | First proof |
|---|---|---|---|---|
| **1** | Impatient twin | +2 to +6 on agent jobs, fewer steps | 45% for +3 | one Kaggle run |
| **2** | LEGO memory | +2 to +6 on long jobs, 0 on short | 40% for +3 | 30 min, laptop |
| **3** | Puzzle book | a quick exam; as fuel +3 | 70% exam, 35–40% fuel | one Kaggle run |
| next | Doubt seats | +2 to +4 on maths and science | 50% | 30 min, laptop |

**The bet: build the impatient twin first.** LEGO memory is the more original idea, and it was my favourite until the last check. The twin wins for three reasons. It aims at agent work, one of Muse's weakest areas, and could help short jobs too [G]. Its effect has been seen by two groups on a model of similar size. And if the nudge fails, its marks are still worth having, because they are the puzzle book.
