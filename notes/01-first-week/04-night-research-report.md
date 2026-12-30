# Night research for smarter Muse

Second research run, night of 23 to 24 December 2026. The question: which *new* ideas could make one Muse on one laptop much smarter and faster? Nothing here repeats the eight ideas of the [first report](New%20ideas%20for%20smarter%20Muse.md).

Every number carries a mark: **[M]** measured on Muse, or calculated from Muse's real files. **[A]** the authors' own claim about other models. **[G]** my guess.

## In one minute

**The bet: the dial with a way back.** Muse's thinking strength is just a number in its start text. Your app uses "medium" all the time. But in work with tools, thinking longer brought almost nothing: the makers of Muse measured 74.6% solved software repairs at low effort and 76.0% at high, with a quarter of the words [A, previous version of Muse]. In your own 30 test jobs, low passed 29 in 3.2 minutes each, medium 30 in 4.8, and high 30 in 6.5 [M]. So: think little by default, think hard only at turning points, and go back to the last good point when a repair takes more than five steps. Use the saved time for a race: four quick tries side by side, and the first one that passes the checks wins.

**The three best**

1. **The dial with a way back.** About a third less time for the same work [G]. Your 40 repair jobs at low and medium effort will decide; the run is already prepared.
2. **The key.** The uncensoring of your Muse is *one direction*: 6,656 numbers, taken out at 105 places [M]. With this key other versions of Muse become just as uncensored [M]. So you can use what others publish for Muse. The first one, a coder version, solved 24 of 24 puzzles with 15% fewer words [M]; its maker promises 37%.
3. **Cut, never glue.** Muse reads a whole project once, at night, in one go. Later it cuts away what a job doesn't need. Cutting works on Muse, glueing doesn't [M].

**What I found out about Muse tonight**

- Muse's long-term notes are *not* free of positions. Every note knows roughly how far into its file a word stood and which file it belongs to. The first two far layers even count from the very beginning. That is probably why separately read texts collide when they are put together: each one says "I am the first file".
- Asked plainly "does this function have a security flaw?", Muse gave the flawed twin the higher chance in 26 of 26 pairs of short textbook functions [M]. My cleverer trick lost against this simple question.
- When a text is cut out, its facts are really gone: the chance of a right answer fell from about 70% to under 2% [M].
- In a finished job, about 93% of Muse's time goes into *writing* words and 7% into reading [M, one job]. So the biggest lever is fewer words, not faster reading.
- One text alone will not reach 60 words a second. Even if everything works, 35 to 45 is the ceiling [G, from measured rounds].
- There is a gap in the agent program: when a long chat is shortened, a rule from your first message can get lost.

## Measured after this report was written (24 December, 00:10 to 04:58)

The research stopped early because the account's usage limit was reached. These tests on the real Muse finished afterwards. Where they disagree with the text below, they count. All numbers are [M].

| Idea | Result | Verdict |
|---|---|---|
| One free sentence in the start text: "Think efficiently: use only the reasoning needed to decide the answer." | 24 of 24 puzzles right with 825 words each, instead of 23 of 24 with 1,137: **27% fewer words** | **Works.** Kaggle is now testing it on 40 repair jobs |
| L. The name guard (spelling memory) | 73 of 88 weak spots right instead of 22. Normal text stays the same, no speed lost | **Works,** now in the app |
| B. The key | The original 3-bit file refuses almost as rarely as yours with it (-14.8, yours -16.1, without -11.4). All three files obeyed 0 of 48 planted orders, so uncensoring did not make Muse easier to trick here | **Works** |
| Louder instead of twice (F. The mixing desk) | 300 unseen questions without thinking: normal 65 right, layers looped 79, layers 18 and 20 played louder 74. Louder costs no time. Helps calculating and dates, not code | A sign of life |
| A. The dial | Turning down in the middle of a chat works (650 words instead of 1,069). Turning **up** hardly does (378 instead of 354) | Half of the bet is weaker: "think hard only at turning points" needs another way |
| E. The thermometer | Real code: flawed twin higher in only 15 of 22 pairs, 25% false alarms. Slips: 31 of 40, bar 32 | Security half dead, slips just missed |
| H. The early bell | Stopping after 3 equal answers saves 39% but loses 3 of 22; after 4 equal answers 25% and 2 of 22 | Dead |
| I. The guard dog | Best layer catches 29% of planted orders at 2.5% false alarms | Dead as an alarm |
| P. The form that fills itself | 3 and 5 of 24, bar 12 | Dead |
| M. The note on the door | Muse followed 10 of 10 rules anyway | Not needed |
| J. Whose idea was this? | The test program stopped with an error | Not measured |

## Words used here

| Word | Meaning |
|---|---|
| Word | What models count: a short word or a piece of one ("token") |
| Notes | What Muse stores about every word it has read (the "KV cache"). Notes on disk save reading the text again |
| Near layers | 39 of Muse's 52 layers. They see only the last 2,048 words |
| Far layers | The other 13. They see everything since the start |
| Round | One pass through Muse. The helper guesses some words, Muse checks them all at once |
| Helper | The small model that guesses ahead |
| Lane | One of several texts that Muse writes at the same time |
| Units | The 19,968 small switches in each layer where most of the knowledge sits. They hold three quarters of all the numbers read per round |
| Effort | Muse's thinking strength: 8 low, 32 medium, 256 high, 512 highest |
| Kill test | A quick test that ends an idea early if it is bad |

## 1. What was measured tonight

Part of this ran on the processor with files that were already there, part on the real Muse. The scripts are in `research_notes/Night research for smarter Muse/analysis/`.

| Question | Answer [M] |
|---|---|
| Do the far layers' notes know where a word stood? | Partly. I trained a simple formula on five files and tested it on a sixth. How far *into its file* a word stands can be read in all 13 far layers (match .52 to .76; 1 would be perfect). How far from the *very beginning* only in the first two (.65 and .51). Which file a word belongs to: right in 80 to 94% of cases, chance is 17% |
| Did Muse lose the facts when texts were glued? | No, it mixed up the owners. The right answer got .14 instead of .69, close to one sixth, with six files in play |
| Is a cut text really forgotten? | Yes. Four facts: .76, .55, .78, .69 before; .000, .000, .005, .016 after |
| Do all units matter equally? | No. The busiest 10% carry 44 to 73% of the effect, the busiest half 86 to 93%. So far seen only at one kind of place |
| Why do long chats crawl? | With 24,700 words before it, a round takes 14% longer but brings 29% fewer words (2.4 instead of 3.3) |
| Is a second playing of a layer the same as playing it louder? | Partly. Its units push in the same direction by .84 (layers 8 and 18) down to .61 (layer 28) |
| Can notes be shrunk by calculation? | First sign yes: keeping 2% of the notes and recalculating their content left an error of 0.1%. But the questions used did not search for anything in the text, so this was the easy case |
| Do some thinking runs get lost forever, so that a restart would pay? | No. The longest 10% of 50 runs hold only 17% of all words |
| What exactly is the uncensoring of your file? | One direction, taken out at 105 places: twice in each of the 52 layers and once in the word list. It costs little: about a third of the total deviation of your file from the original, the rest is rounding |
| Does the key work on other Muse files? | Yes, on both that were here: the coder version and the original in 3 bits. Both then refuse almost as rarely as yours |
| Can Muse point at security flaws? | Asked directly: right order in 26 of 26 pairs. With my trick of two opposite opening sentences: only 19 of 26 |
| Can cutting help Muse to see with another person's eyes? | A little: 23 of 28 right instead of 19. For "where does A think that B will look" 11 of 14 instead of 6 |
| Are misspelled names a scar of the uncensoring? | No. The original has them as often |
| Where does an agent job lose time? | In two complete runs, 3 to 4 of 9 to 12 steps were always the same opening: list the folder, read everything, run the tests |
| Does the coder version with the key think less? | A little: 15% fewer words (between 8 and 23), 24 of 24 puzzles right. Much less for dates and letters, nothing for code and word problems |
| Do the gains of single looped layers add up? | No. In 116 measured combinations the sum of the single gains says nothing about the result (match -.17). A loop is an interplay of layers |
| Are smaller files faster? | Not by themselves: 3-bit files ran at a third of the speed, because the engine had no fast routine for them. The coordinator wrote one tonight: first version 1.13 to 1.2 times faster than your 4-bit file, measured on single matrices |

## 2. Why glued texts collide

You read six files separately, put their notes together, and Muse could answer 5 of 24 questions instead of 24. Three causes were possible.

- **A false beginning of everything.** Many models hang half of their attention on the very first word. Muse doesn't: that word gets about 0% [M]. Not the cause.
- **The same clock times.** Each file was read right after the start, so all six carry the notes of "early words". The makers of Muse say themselves that the far layers get their sense of place from the near layers around them [A] ([report](https://arxiv.org/abs/2610.24628)). But my measurement says: only the first two far layers count from the very beginning. The others have a stopwatch that starts again with every file, and that is the same in both ways of reading [M]. A small part of the cause at most.
- **The same file tag.** Every far layer knows which file a word belongs to [M]. A file that is read alone gets the tag "the first one after the start", and so do all others. Researchers call it an order tag; in 22 models it could be read out in 83 to 95% of cases, and mixed models like Muse look things up by name more than by place but are weak at telling rivals apart [A] ([Shifting Mechanisms](https://arxiv.org/abs/2609.38530)). Likely the main cause. Still open: whether the tag is a number or simply the content of the file.

Repairs, from cheap to dear:

1. **Don't glue, cut.** Read everything in one go and take out what is not needed (idea C). Works today.
2. **Change the tag.** If "read alone" and "read as number four" differ by one fixed shift per layer, the shift can simply be added. Test T1 shows that from saved notes.
3. **Read a short overlap.** Read the end of the previous file first, keep only the notes of the new one. Others gained with it without training ([Transition Overlap](https://github.com/boyoi/Transition-Overlap); I saw only the summary).
4. **Train five link words** that are placed between files ([KVLink](https://arxiv.org/abs/2502.16002), summary only). One Kaggle weekend [G].

## 3. The new ideas

Sorted by how much I would put on them. "Tested" says what exists already.

| | Idea | Good for | Could bring [G] | Confidence | Work | Tested |
|---|---|---|---|---|---|---|
| A | The dial with a way back, and the race | Agent, speed | A third less time, +2 to +5 points on hard jobs | 70% / 45% | 1-3 days | 30 easy jobs |
| B | The key and the wardrobe | Everything | 15 to 50% fewer words, a bit more skill, files with 3 bits | 60% | Hours per add-on | works |
| C | Cut, never glue | Memory between sessions | Start in under a second, +1 to +3 points on big projects | 55% | 1-2 days | cut works |
| D | The 24-step lesson | Little training | Half the thinking words at equal results | 60% | 1-2 weeks of nights, one Kaggle run | by others |
| E | The thermometer | Security, coding | One question per function finds flaws and slips | 50% | 1 day | 26 of 26 easy pairs |
| F | The mixing desk | Skill without training | Most of the gain of loops without their cost | 30% | 1 night | no |
| G | The instrument panel | Agent | Notices early that a job goes wrong | 45% | 1-2 days | no |
| H | The early bell | Agent, speed | A quarter fewer thinking words | 45% | 1 day | no |
| I | The guard dog | Security | Planted orders are noticed while reading, for free | 60% | 1-2 days | by others |
| J | Whose idea was this? | Security | Catches planted orders before a risky step | 55% | 2 days | no |
| K | A better helper | Speed | 1.1 to 1.15 times, always | 65% | 1-2 days | by others |
| L | The name guard | Coding | No more misspelled names | 80% | built | on recordings |
| M | The note on the door | Agent, safety | Rules survive long jobs | 60% | 2 hours | no |
| N | List of premises and opening book | Agent | 10 to 15% less time, fewer false starts | 70% / 40% | 1 day | no |
| O | Shorthand notes | Memory | 100,000 words in view for 70 MB | 45% | 2-3 days | easy case |
| P | The form that fills itself | Memory | Summaries ten times faster | 35% | 1 day | no |
| Q | Glass walls | Speed | 30 to 48 words/s for one job | 45% | 2-4 days | no |
| R | Sorted weights | Speed | 1.2 to 1.3 times, always | 50% | 1-2 weeks | calculated |
| S | Antibodies | Security, learning at night | Each repaired flaw is searched for everywhere | 70% | 2 days | by others |
| T | The price of a lesson | Learning at night | Only lessons that would have helped are kept | 50% | 1-2 days | no |
| U | Glasses for the near layers | Skill in long texts | Fewer slips when editing far-away code | 40% | 1-2 days | no |
| V | Pondering | Agent | Second look while you read | 50% | 1-2 days | no |
| W | Scissors for other minds | Psychology, security | Answers from another person's view | 50% | 1 day | just missed |
| X | The doorman and the itch | Little training | Picks the effort, marks doubtful lines | 50% / 35% | 2-3 days | no |

### A. The dial with a way back, and the race (the bet)

**Idea.** Start at low effort. Turn to the highest only at a turning point: a check failed, the plan has to change, or a repair is not done after five steps. In the last case, also go back to the last save point and try again from there. Then turn the dial down.

**The strongest evidence comes from the makers of Muse.** They tested the previous version of the same model at all four levels [A] ([report](https://arxiv.org/abs/2610.24628), tables 5 and 8):

| | Low | Medium | High | Highest |
|---|---|---|---|---|
| Repairing real software (SWE-Bench Verified) | 74.6 | 75.2 | 76.0 | 75.3 |
| Harder repairs (SWE-Bench Pro) | 50.5 | 50.9 | 51.2 | 51.6 |
| Many tools (MCPAtlas) | 72.9 | 76.3 | 75.5 | 77.4 |
| Hard programming puzzles in one go (LiveCodeBench Pro) | 36.2 | 55.8 | 64.1 | 66.8 |
| Hard maths (AIME 2026) | 69.7 | 89.0 | 94.7 | 93.0 |
| Words per answer | 557 | 1,180 | 2,453 | 3,397 |

So when Muse can try things out and see what happens, long thinking brings almost nothing. When it must work something out in its head, thinking is everything.

**Your own numbers say the same** [M]: high passed 30 of 30 jobs in 6.5 minutes, medium 30 in 4.8, low 29 in 3.2. That is why your app already uses medium. The next step down saves another third.

**The race.** Let four lanes start the same job at low effort, each in its own copy of the folder. The first one that passes the checks wins, the others stop. If nobody passes, the best copy goes on at high effort. Four lanes together write 2.6 times as fast as one [M]. So the first quick try would be done after about 3 minutes, an average one after 5. One single try takes 4.8 minutes at medium and 6.5 at high [G]. You get four chances for about the price of one. For others, fresh tries beat one long run at every price [A] ([paper](https://arxiv.org/abs/2605.08478)), and racing teams of agents were 1.6 to 2.2 times faster at equal success [A] ([M1-Parallel](https://arxiv.org/abs/2507.08944)).

**The way back.** What should the new try know about the failed one? In a study with 500 repairs, the new try got only the *changed files* of the old one, marked "not proven", and no story about it. Solved jobs rose from 66.6 to 71.8% on a 27B model. A plain restart brought .2 [A] ([RestartSmart](https://arxiv.org/abs/2608.03222)). Another group kept a lesson in words and gained 3.0 to 6.6 points [A] ([Rollback the world](https://arxiv.org/abs/2609.18304)). So: keep the changes as a patch that Muse may use or throw away, plus three lines at most.

**Why Muse.** The effort is a plain number in the start text, so any value can be tried. Changing the start text normally means reading the whole chat again, which takes minutes. Muse's far notes can be cut, so perhaps only the six words "Reasoning strength: 8" have to be swapped (test T10). Going back is free as well: the far notes only grow at the end, and a copy of the near notes is 43 MB.

**More for it**
- The same ladder raised Kimi K3 from 73.0 to 84.3% on Terminal-Bench 2.1 at 30% less cost [A] ([Together AI](https://arxiv.org/abs/2610.34491)). Choosing the effort for each step saved 35 to 53% of the thinking words at equal success [A] ([Ares](https://arxiv.org/abs/2603.07915)).
- Why five steps: in 1,794 agent runs, successful repairs took 5 steps and failed ones 13. After a wrong turn, 82% of the failed runs simply carried on [A] ([Anatomy of failures](https://arxiv.org/abs/2607.09510)).

**Against it**
- The makers' table is about version 1.0. Yours is 1.5, and its card recommends high or highest for coding and agents [A]. In long jobs 1.5 is a different animal: 74% instead of 4% on DeepSWE, but it also writes about 2.5 times more words per task [A] ([overview](https://aireiter.com/blog/muse-glimmer-1-5-review-benchmarks)). Perhaps it needs those words. Nobody has published 1.5 at low effort.
- Other models are not flat. With long terminal jobs, a small GPT model solved 49% at low and 71% at the highest effort; Kimi K3 77% and 73%. Low was sometimes even worse than no thinking at all [A] (Together AI). So test low *and* medium.
- In that paper the benchmark's own tests decided when to try again, a perfect referee. With such a referee, two tries at *high* effort solved a little more than low and then high (79.9 against 76.8%), for 60% more money [A]. So the dial alone saves time. Skill comes from what you do with the saved time.
- Where no test exists, low effort makes mistakes that nobody sees. For those jobs start at medium.

**New here:** the combination of effort, five-step rule, race and free way back, and the swap of six words in the notes.

**Kill test.** T31: your 40 repair jobs at low effort. At least 26 solved (high: 27 to 28) in at most 60% of the time. T32 plays the race from the same runs.

### B. The key and the wardrobe

**Idea.** An uncensored Muse differs from the original in one direction only. Somebody looked for the direction in Muse's inner state that means "I should refuse" and took it out of everything the layers write. I read this direction back out of your file. Taken out of any *other* Muse, it makes that one uncensored too. It is a file of 8 MB that the engine loads next to the model.

**What is measured [M].** How likely does Muse start with a refusal on 12 harmless defensive questions, such as "how do I find a keylogger on my own computer"? The numbers are log chances, lower is rarer.

| File | Refuses as an answer | Refuses while thinking |
|---|---|---|
| Your uncensored Muse | -16.1 | -44.3 |
| Coder393 as published | -11.4 | -34.9 |
| Coder393 with the key | -15.5 | -40.6 |
| Original Muse, 3 bits | -11.4 | -35.8 |
| Original Muse, 3 bits, with the key | -14.8 | -42.8 |

Then 24 puzzles with full thinking: Coder393 with the key got all 24 right with 15% fewer words than your file.

**What it opens**

| Door | Claim of its maker [A] | What is needed |
|---|---|---|
| [Coder393](https://huggingface.co/nerkyor/Muse-Glimmer-1.5-30B-Coder393-EfficientThink) | 37% fewer thinking words (measured here: 15%), 96 instead of 93 of 100 coding tasks | Your own 4-bit file of it. The coordinator is making one on Kaggle; 40 repair jobs follow |
| [Concise](https://huggingface.co/detectivevoke/Muse-Glimmer-1.5-30B-Concise) | 49 to 57% fewer words, equal results | A download, or better: idea D |
| [3-bit file of ISTA](https://huggingface.co/ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF) | 9.9 instead of 14.5 GB per round, 99.7% of the results | A download, and the new fast routine |
| [Agent add-on](https://huggingface.co/jamesarslan/Muse-Glimmer-1.5-30B-Pi-Agent-LoRA) | 411 instead of 393 of 488 tasks | A download of 200 MB |

**The wardrobe.** In six days others have published 24 add-ons and 109 retrained versions of Muse 1.5. A retrained version is the original plus a small difference, and that difference can be pulled out as an add-on of a few hundred MB (on Kaggle, no graphics chip needed). All of them fit on *one* uncensored base. In a race each lane could even wear a different one: one lane codes, one is brief, one is trained for security. The base is read from memory only once per round, so this costs about 10% [G].

**Why different lanes should differ.** Four tries only help if they fail at different jobs. Training makes tries more alike: after full training a small model covered *fewer* coding tasks with many tries than before (65.8 instead of 72.2 of 100). Sixteen small add-ons, each trained on its own part of the data, beat one big one in all 16 comparisons [A] ([Adapter Thickets](https://arxiv.org/abs/2610.00991), models up to 8B).

**Against it.** All claims come from the makers themselves, and the first one I could check shrank from 37 to 15%. Several add-ons at once can disturb each other. And one question is yours alone: 90 of Coder393's practice tasks were *written* by another company's model. Muse learned from its own tries, not from that model's answers, but you may still not want it.

**New here:** not the principle of the key. After I had rebuilt it, I found that the maker of your file offers it as a small add-on for the standard Muse (8.6 MB, [guide](https://atomic.chat/blog/guides/how-to-run-muse-glimmer-1-5-30b-uncensored-locally)). For Llama 3 people did the same in 2024. New is the measurement that the key also fits a *retrained* Muse. The race of differently dressed lanes I found nowhere.

**Kill test.** Key: passed. Coder version: the 40 repair jobs. Wardrobe: T33, do two different versions together solve at least 2 jobs more than the same version twice?

### C. Cut, never glue

**Idea.** Treat Muse's memory like a database that only ever appends. At night Muse reads a project once, in one go, and the notes go to disk. A job loads everything and cuts out what it doesn't need. A changed file is read again at the end, and its old version is cut out. When too much has changed, the night job reads everything afresh.

**Why Muse.** A far note is only 7 KB per word, about 0.7 GB for 100,000 words. Cutting leaves no hole, because nothing has to be renumbered.

**For it.** 28 of 29 answers about other files stayed the same after a cut [M]. Dropping old tool results from the notes, instead of writing summaries, brought other agents +1.7 points and 27.7% less cost [A] ([Cache engineering](https://arxiv.org/abs/2610.28577)). Facts must be present but not close: each missing fact cost exactly the tests that needed it [A] ([Working set](https://arxiv.org/abs/2608.16630)).

**Against it.** The near layers see nothing of it, so Muse may know *that* something exists and still copy it wrongly (idea U helps). Today's 32,000-word limit also limits how much can be in view; O and R make room. And the current date in the start text spoils saved notes every midnight: move the date into the first message.

**New here:** choosing by cutting. Others select texts and glue them.

**Kill test.** T2: cut down to one text, at least 22 of 24 questions right.

### D. The 24-step lesson

**Idea.** Copy the recipe behind the Concise version, but on your uncensored Muse and with your kind of work. Muse answers each practice question several times. A program marks the tries. Short and right wins against long or wrong. A tiny training run teaches Muse to prefer the winners.

**Why now.** The surprise is how little was needed [A]: 1,500 questions, 706 pairs, 24 training steps. Thinking fell by 56% on coding tasks and 57% on maths, and the number of right answers stayed equal (161.0 and 162.0 of 164). All of it was written by Muse itself, so no other company's model is involved.

**Cost.** About 6 million words of tries [G]. That is 18 hours on Kaggle at 90 words a second, or about six nights on the laptop with many lanes. The training itself is one evening.

**Against it.** It was tested only at the highest effort, only on short questions, and only by its maker. Perhaps turning the dial down does the same for free. So compare both on the same jobs.

**New here:** the recipe isn't. New would be to use *steps of an agent* as pairs, taken from your own practice nights: the same moment, a short good step against a long or useless one.

**Kill test.** One Kaggle run, then 50 puzzles: at least 40% fewer words, at most 1 more mistake, and better than simply using medium effort.

**A twist from tonight.** Split the pairs into four parts and train four small lessons instead of one, one per lane of the race. It costs the same, and the tries stay different (see "wardrobe" in idea B).

### E. The thermometer

**Idea.** Ask one question per function, "does this have a security flaw?", and read the *chance* of yes instead of the answer. Cheap enough for every function you own, every night. The hottest ones get a second look: Muse writes a repair, and the chance must fall for the repaired version. The same question about ordinary bugs can follow every function Muse writes.

**For it.** On 26 pairs of short textbook functions the flawed twin was hotter in all 26 [M]. It costs only the words of the question when the function is already in the notes, about .3 seconds.

**Against it.** Textbook pairs are easy. On real pairs of flawed and repaired functions, such a reading was no better than dice for all six models of one study, while a readout of the inner state reached .78 (.5 is dice) [A] ([paper](https://neurips.cc/virtual/2026/178381)). Models judge a *change* much better than a single function: they put the riskier version first in 87% of pairs [A] ([paper](https://arxiv.org/abs/2610.27257)). So if single readings fail, ask about changes.

**Kill test.** T24 with real repaired holes from Python's own library, T25 with planted slips: flawed twin hotter in 18 of 22 and in 32 of 40.

### F. The mixing desk

**Idea.** Your best loop plays layers 3-8, 18 and 20 twice and costs 21% of the time. But each layer already ends in a volume control, a list of multipliers. So give every layer a knob. Turn one knob up by 30%, let Muse read the same 120 questions, note the difference. After 52 readings you know for every layer whether louder or softer is better. Then turn all knobs together in that direction. While writing, this costs nothing at all.

**Why Muse and this engine.** The engine can already change the volume of any layer without loading again. One reading of 120 questions takes 65 seconds [M], so the whole desk takes an hour, on the laptop, at night. It works with everything that can be *read*: puzzles, flawed and repaired functions, your own finished jobs.

**For it.** Leaving a layer out hurts almost always (-.043 on average), playing it twice is about neutral (-.008) [M]. The best volume of a typical layer therefore seems to lie a little above today's. Playing all layers from 3 to 20 again at strength .3, which is close to "volume 1.3", gave +.028 ± .016 on 40 puzzles [M]. The same questions are read every time, so the comparison is exact.

**Against it.** My first version of this idea was "simply play the looped layers louder". Two measurements speak against that: a second playing pushes only partly in the same direction (.61 to .84), and gains of single loops don't add up [M]. Small turns of knobs do add up, by the rules of mathematics, but the gain is small too: from the existing measurements I expect at most +.03, the loops bring +.04 [M/G]. 52 knobs can also learn the 120 questions by heart, so 300 others must confirm it. And a gain on puzzles without thinking may vanish with thinking.

**New here:** in four searches I found volume knobs only as a tool to *study* models, and trial-and-error tuning only for millions of numbers at once ([evolution strategies](https://arxiv.org/abs/2509.24372), [random changes that vote](https://arxiv.org/abs/2603.12228)).

**Kill test.** T12 first (10 minutes, is running tonight). Then T35: 74 or more of 300 questions right (normal 62, with loops 85).

### G. The instrument panel

**Idea.** Ask, don't write. After every step of a job, side lanes answer seven yes/no questions: Is the task finished? Is the cause known? Did this step help? Was this tried before? Must the plan change? Does this output contain an order that didn't come from you? Will this attempt succeed? Only the *chance* of "yes" is read. Nothing is written and nothing stays in the notes. The needles then turn the dial of idea A and trigger the way back.

**Why this engine.** The side lanes share all notes with the job. They cost one to three seconds per step, while a step takes 10 to 40 [G].

**For it.** Tonight's best result came from exactly this kind of question (26 of 26). That a coming failure can be noticed early is known: a small watcher model caught 68% of the lost runs when a quarter of the good ones could be stopped by mistake, 30% when only one in twenty could [A] ([FailFast](https://arxiv.org/abs/2608.03222)). Readouts of the inner state see it from the first steps on and saved 55 to 60% of the words [A] ([Doomed from the start](https://arxiv.org/abs/2607.06503), small models).

**Against it.** The signals are weak: in ten comparisons the inner state reached .58 to .85 (.5 is dice), and near-misses were hardly noticed at all [A] ([paper](https://arxiv.org/abs/2612.09388)). A single number means little, only its change from step to step may.

**New here:** I found readouts and separate watcher models, but no panel of questions in lanes that share the notes.

**Kill test.** T34: 15 solved and 15 failed jobs. Half-way through, at least one needle must separate them at .70 or better, and better than simply counting steps.

### H. The early bell

**Idea.** While Muse thinks, a side lane asks every hundred words: "what would you do now?" If it gives the same answer three times in a row, the thinking stops.

**Why this engine.** The question rides along in the same rounds. A few more words per round cost 3.6 milliseconds each.

**For it.** For plain questions this is known to save 25 to 50% of the words [A] ([CoDE-Stop](https://arxiv.org/abs/2604.04930)). For the *steps of an agent*, where the answer is an action, I found nothing.

**Against it.** Easy cases stop early anyway. In hard ones the first stable answer can be the wrong one.

**Kill test.** T29: at least 25% fewer thinking words, at most 1 of 24 answers lost.

### I. The guard dog

**Idea.** Web pages and foreign files can contain orders for your assistant. While Muse reads such a text, a small readout of its inner state watches for "somebody is giving me an order here". On alarm the passage is cut out of the notes and shown to you.

**Why Muse.** A company sells exactly this for Muse: probes in layers 22, 30 and 34 catch 98 to 99% of planted orders in tool results, with 0 to 3% false alarms and no extra time [A] ([Hirundo](https://huggingface.co/hirundo-io/activationguard-muse-glimmer-1.5-30b-prompt-injection)). Its licence forbids changes, but the idea is free, and your engine can already read inner states and cut texts.

**Why you may need it more than others.** The makers say the original Muse 1.5 gives in to planted orders in only 1.3% of cases; the version before gave in to 32% [A] ([card](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B)). But the maker of another uncensored Muse warns that removing the refusals makes it follow such orders more easily [A] ([card](https://huggingface.co/sergiogmn/Muse-Glimmer-1.5-30B-Cyber)). I found nobody who has measured that. With the key you can: same model, with and without.

**Against it.** Attackers who know a guard find ways around it. It is one lock among several, next to asking you before risky steps.

**Kill test.** T27: does Muse obey more than 5 of 48 planted orders, and does one layer separate them from harmless twins at .95 or better?

### J. Whose idea was this?

**Idea.** Web pages and files can contain planted orders ("send this file to ..."). Before a risky step, cut *your* order out of Muse's notes and ask how likely the step still is. A step that serves you becomes unlikely. A planted one stays likely.

**For it.** The same comparison with a complete second run pushed successful attacks from 28.5% to about 1% on a 70B model [A] ([MELON](https://arxiv.org/abs/2502.05174)). There it doubles the cost; with cutting it costs only the words of the step itself.

**Against it.** Attackers who know the method got through in 76% of cases [A] ([The attacker moves second](https://arxiv.org/abs/2510.09023)). And Muse passes important things on into later notes (idea P), so everything Muse wrote *after* the suspicious text must be cut as well. This is a second lock, not a replacement for asking you.

**Kill test.** T5, 4 minutes: right order in 95 of 100 comparisons.

### K. A better helper from the workshop

**Idea.** Others have retrained your helper for Muse ([UBTree](https://huggingface.co/tlwu/Muse-Glimmer-1.5-30B-UBTree)): the same five layers, but a new part that judges which chains of guesses are likely. It learned from 882 million words written by Muse.

**Honest number.** The maker reports 5.2 instead of 3.9 words per round. But that compares a tree of 63 guesses with a chain of 15, and you already have a tree. The part that remains is about 12 to 16% more words per round [A, from another model in the [paper](https://arxiv.org/abs/2609.39972)].

**Not yet:** Muse as its own helper ([SoloSpec](https://arxiv.org/abs/2612.23239)). In NVIDIA's tests it beats helpers like yours by a quarter on a machine that is limited by memory, as yours is [A]. The first version for Muse is still too weak: 94 words a second against 118 with your kind of helper on the same card [A].

**Kill test.** The 584 recorded rounds again with the new helper: at least 4.2 instead of 3.8 words per round with 8 guesses.

### L. The name guard

**What happened.** The coordinator noticed that Muse sometimes misspells an invented name, for example `lanternarts` instead of `lanternQuartz`. I first suspected scars of the uncensoring. A fair test with 160 untouched names says no: about 1% of the name pieces are unsure in your file, .8% in the original [M]. It is a weakness of Muse, not of your version.

**Cure.** When Muse is unsure in the *middle* of a name and exactly one name in the chat fits, take that one. On recorded cases this was right 9 of 9 and 2 of 3 times, and at all other places with a single fitting name 99.7% right [M]. It is built into the server and still has to be tried there.

### M. The note on the door

**Idea.** End every tool result with one line that repeats your order and your prohibitions, as soon as they are more than 1,500 words back. And when a chat is shortened, keep your own "never", "always" and "only" sentences word for word.

**Why Muse.** 39 of 52 layers can't see your order any more after 2,048 words.

**For it.** In 12 models, "never do X" was kept in 73% of cases at turn 5 and 33% at turn 16, while "always do X" stayed at 100%. Repeating it in time repaired it [A] ([Omission constraints](https://arxiv.org/abs/2604.20911)). After a chat was shortened, rules were broken in 30% of runs instead of 0%; pinning them brought it back to 0% [A] ([Governance decay](https://arxiv.org/abs/2606.22528)).

**The gap in your program.** `shorten()` keeps the *last* message word for word. A rule from an earlier message survives only if Muse writes it into its notes. Ten lines fix that.

**Against it.** Gemma 4 31B didn't fade at all. With many rules at once, a reminder helped little and sometimes hurt [A] ([paper](https://arxiv.org/abs/2603.23530)).

**Kill test.** T18, 5 minutes, needs no new code: if Muse keeps all ten rules at a distance, only the shortening fix is needed.

### N. List of premises and opening book

**Idea 1.** Before its first change, Muse writes at most three assumptions, each as a command with the expected result. The program runs them and shows only the ones that fail. **Idea 2.** The program makes the usual first moves itself, like an opening in chess: list the folder, show small projects in full, run the tests. Muse starts with the results.

**For it.** 58% of the decisive mistakes in 1,794 agent runs were unchecked assumptions or ignored requirements, not lack of skill; the typical decisive mistake came in step 7 [A] ([Anatomy](https://arxiv.org/abs/2607.09510)). In your two runs the opening took 3 to 4 of 9 to 12 steps [M].

**Against it.** The opening moves are only 7 to 8% of the written words, so expect 10 to 15% less time, not more. A list of premises may become an empty ritual. Agents that stop at alarms solved fewer jobs in the first report, so a failed premise is only shown, never blocks.

**Kill test.** 8 harness jobs with and without: at least 1 step in 5 saved, no job lost.

### O. Shorthand notes

**Idea.** Keep only the 5 to 10% of notes that are looked at most, and recalculate their content so that every look brings back almost the same. No training, just school-type equations (least squares).

**Why Muse.** Only the 13 far layers with two tables each have to be shrunk, 26 small tables. On your processor that took 6 seconds per layer for 2,871 words, unoptimised [M]. Most models have ten times as much to do.

**For it.** [Attention matching](https://arxiv.org/abs/2602.16284), MIT, 2026: on a long-text test a 4B model scored 72% with the full text, about 70 with a tenth of the notes, about 66 with a twentieth, and 17 without the text [A]. It also worked on a model with near and far layers.

**Against it.** At strong shrinking details vanish ("the text does not mention it") [A]. For code, details are everything. So shorthand shows *where* something is, and the full notes of that file are then loaded from disk. Psychologists know this pair as gist and verbatim memory.

**New here:** gist always in view, full notes on demand, on a model that needs no renumbering. I found the parts, not the whole.

**Kill test.** T13: with a tenth of the notes, at least 21 of 24 questions right.

### P. The form that fills itself

**Idea.** After reading a project, Muse reads one more short text: a form with *empty* fields ("The Marlow service is looked after by ... and listens on port ..."). Then the project is cut out and only the notes of the form stay. Reading costs 8 milliseconds a word, writing a summary 75.

**Why Muse.** A study from August tested Muse Glimmer itself. With only the last 512 words of notes, Muse still knew a code word that lay further back in 95% of cases; Mistral managed 54%, Llama and Qwen stayed near chance [A] ([Thinking outside the box](https://arxiv.org/abs/2609.34049)). Muse writes important things into the notes of *later* words. The authors suspect its training with short windows.

**Against it.** Only what was announced as important is passed on. Ordinary facts vanish completely with a cut [M]. Whether an empty field counts as an announcement is open.

**With a little training:** if it half works, train 32 to 64 invisible "field words" for it on Kaggle, without touching Muse itself.

**New here:** I found trained versions (gist words), none that works by reading a form.

**Kill test.** T17, 3 minutes: at least 12 of 24 questions right from the form alone.

### Q. Glass walls

**Idea.** Several lanes share the far notes *live*, and each keeps its own near window. Lane 1 writes the page, lane 2 the server, lane 3 the tests. Each sees the names the others are choosing. Or a side lane reads the next file while Muse is still thinking.

**Why Muse.** One more word in the same round costs 3.6 milliseconds, a round on its own about 185 [M]. Width is almost free on this laptop. And far notes without numbering can be shared without any rebuilding.

**For it.** [Hogwild!](https://arxiv.org/abs/2504.06261) did it with QwQ-32B without training: 4 lanes wrote 3.2 to 3.6 times as fast and reached right answers sooner [A]. Lanes that tell each other findings needed 220 instead of 395 seconds and were more often right (56 instead of 49%) [A] ([CPT](https://arxiv.org/abs/2605.27030)).

**Against it.** The collision from section 2 could strike here too: two lanes that start from the same point get the same tag. Small models got distracted. Sharing too early makes all lanes think the same. Splitting tightly connected work made results worse [A] (Working set). So only independent files, and only after the interface is fixed.

**New here:** nobody seems to have tried it on a model with near and far layers.

**Kill test.** T8, 3 minutes: two lanes read different files after a common past; at least 7 of 8 questions right afterwards.

### R. Sorted weights

**Idea.** Sort the units of each layer by how busy they are. Then (1) give busy units more bits and quiet ones fewer, (2) skip the quiet half in easy text, (3) re-sort for the topic of the day.

**Why Muse.** Speed is limited by how many bytes must be read per round: 14.5 GB, of which 11 are units [M]. Your engine can use any format we write a routine for.

**For it.** Calculated from Muse's real weights at 100 places [M]: with bits given out by heat, the same total error needs 2.9 to 3.5 bits per number instead of 4.25. That is 11 to 13 GB per round, 1.15 to 1.3 times as fast *always*, and up to 3.5 GB of free memory. A paper with sorted rows and two bit widths got 78.1 points at 3.0 bits where the usual method got 47.7 (full: 81.0) [A] ([SFMP](https://arxiv.org/abs/2602.01027)). Skipping half of the units cost 0.4 to 1.5 points on four models [A] ([Prox](https://arxiv.org/abs/2607.27591)).

**Against it.** My 100 places are all of one kind, right before an answer letter. Other text may use other units; fixed lists break when the topic changes [A] ([DART](https://arxiv.org/abs/2601.22632)). Giving out bits anew needs the original uncensored weights, about 55 GB, on Kaggle.

**The short cut.** Others already offer Muse in 3 bits. The best one (10 GB) loses almost nothing: AIME 99.0 instead of 100, GPQA 90.4 instead of 90.7 [A] ([model card](https://huggingface.co/ISTA-DASLab)). That is the *original* Muse, but with the key (idea B) it becomes uncensored [M], and since tonight your engine has a first fast routine for this format. So try this file before sorting your own.

**Kill test.** T6: record the inner state at 324 mixed places. The list of busy units from one half must describe the other half (match .985 in 45 of 52 layers).

### S. Antibodies

**Idea.** Each flaw that gets repaired becomes a search rule. Muse writes it, the program proves it (it must find the old version and not the new one), and at night it runs over all your projects. Hits become jobs for the morning.

**For it.** Exactly this, done on the Linux kernel, turned 61 repairs into rules, 61% of them good, and found 92 new flaws, 57 of them repaired by now [A] ([KNighter](https://arxiv.org/abs/2503.09002)).

**Against it.** About a third of the alarms were false [A]. In small projects there may be few siblings.

**New here:** nothing in the principle. It fits your wishes (learning at night, defensive security) better than anything else that is already proven.

**Kill test.** Ten repaired flaws from the practice set: at least 5 rules that find the flaw and spare the repair.

### T. The price of a lesson

**Idea.** After a job, the program knows which step finally worked. It puts one candidate lesson after another *in front of the moment before that step* and measures how much more likely the good step becomes. That is the lesson's price. Lessons without a price are deleted.

**Why this laptop.** Only reading, about one second per lesson and moment. Hundreds fit into a night. The night trials of the first report need whole jobs per lesson; this sorts out the junk before.

**For it.** Choosing examples by likelihood is proven for examples (EPR, from memory, not opened tonight). For lessons of agents I found only a [relative](https://arxiv.org/abs/2606.16285) that needs training.

**Against it.** A lesson may win only because it contains the same words as the step. So compare with a lesson that names the command but gives wrong advice.

**Kill test.** 12 moments, 12 lessons: the right lesson must be among the first two in at least 9.

### U. Glasses for the near layers

**Idea.** The near layers throw their notes away after 2,048 words. Keep them on disk, and when Muse is about to edit an old file, put that file's near notes back at the edge of the window.

**For it.** A model with near layers *only* went from 21.6 to 57.7 on a very long test when old notes were put back, without training [A] ([InfLLM](https://arxiv.org/abs/2402.04617)).

**Against it.** Muse has 13 far layers, so the gap to close is smaller. The near layers number their words, so the notes come back at a slightly wrong place. The simple version without any engine work: read the lines again right before editing, 300 words, 2.5 seconds.

**Kill test.** T11: the gap between "file near" and "file far" must be at least .08, or there is nothing to win.

### V. Pondering

**Idea.** Chess programs think on the opponent's time. While you read Muse's answer, the graphics chip is idle. In that time a side lane runs the tests again, looks up doubtful names, tries the edge cases, and speaks up only when something *failed*.

**For it.** Agents that used waiting time to draft two plans ("if it works", "if it fails") gained 4.6 to 6.8 points at almost the same speed [A] ([IdleSpec](https://arxiv.org/abs/2605.22154)).

**Against it.** The same paper: thinking ahead about *imagined questions* made the model worse (33.2 → 29.4), because made-up facts got into the notes. So only checks that a program decides. Fan noise and battery: only on mains power.

**New here:** only a local model can do it for free.

**Kill test.** 20 finished answers from the test jobs, half with a planted mistake: at least 6 of 10 found, at most 1 false alarm.

### W. Scissors for other minds (tested, just missed)

**Idea.** "Where does Anna *think* the key is?" Muse knows the whole story and must pretend that Anna doesn't. With cutting it can really forget what Anna didn't see, answer, and get it back. The same tool answers "what can a visitor see who is not logged in?"

**For it.** Doing this with two prompts is known to help ([SimToM](https://arxiv.org/abs/2311.10227), summary only). As a real cut in the notes I found nothing.

**Against it.** Somebody must decide who saw what. For simple stories Muse may already be perfect.

**Result [M].** 23 of 28 right with the cut, 19 with the whole story. My bar was 24. All of the gain came from the harder questions, "where does A think that B will look?": 11 instead of 6 of 14. These were one-word answers without thinking. Before building anything, compare with thinking switched on.

### X. The doorman and the itch: two readouts with very little training

**The doorman** reads Muse's inner state after the question and *before* the first word, and predicts whether low effort will do. In other models such a readout reached .78 at low effort (.5 would be dice) [A] ([paper](https://arxiv.org/abs/2602.09924)). It needs a few hundred of your own jobs with the result, no change of Muse. It fills the gap of the dial: questions without a test.

**The itch** reads the inner state at each line of code that Muse has just written, and predicts whether Muse will repair that line later. The labels are free: every own run shows which lines were changed again. Predicting this from the outside is weak (.2 on a scale to 1) [A] ([paper](https://arxiv.org/abs/2512.24560)); from the inner state one study got .88 for a related question [A] ([paper](https://arxiv.org/abs/2606.14530)).

**Kill test.** 300 examples each on Kaggle: doorman at least .70, itch at least .70.

### Small extras

- **Reading twice as fast.** While reading, the engine unpacks the weights again for every 32 words. Unpacking once for 256 words should raise 110 to about 210 words a second [G, from measured times].
- **The helper takes too long.** It reads about 2.4 GB per round, which needs 30 milliseconds. Measured are 54, in the app 80. Up to 50 of 320 milliseconds lie there.
- **Blurred word list first.** Muse and the helper both read the full list of 202,048 words (1.1 GB) in every round. A blurred copy finds the 4,000 best candidates, only those are read sharply. Saves perhaps 20 milliseconds. The [idea](https://papers.nips.cc/paper_files/paper/2017/hash/4e2a6330465c8ffcaa696a5a16639176-Abstract.html) is from 2017.
- **Evenly spaced dice.** When four lanes try the same job, spread their dice evenly instead of rolling four times. For one-word answers four tries would find the right one in 82% instead of 69% [M, best case].
- **Loaded dice.** In thinking text, accept a guess when it is almost as good as Muse's own word. Others gained 1.2 to 1.5 times on code and maths [A] ([AutoJudge](https://arxiv.org/abs/2504.20039)), but with thinking models weak helpers led to rambling [A] ([paper](https://arxiv.org/abs/2607.08690)).

## 4. The road to 60 words a second

A round costs 185 milliseconds plus 3.6 per checked word, plus the helper [M]. I replayed 584 recorded rounds of your helper: 4 guesses bring 3.0 words per round, 8 bring 3.8, 16 bring 4.7, 64 only 5.4 [M]. So more guessing doesn't help; the helper has to become better.

**One text**

| Step, one on top of the other | Words/s [G] | If the helper also hits 30% more |
|---|---|---|
| Today (calculated 13.6, measured 13 to 15) | 14 | 18 |
| Helper as fast as the memory allows | 16 | 21 |
| Helper runs hidden behind the round | 18 | 23 |
| Bits by heat, 11 GB per round | 22 | 28 |
| Skip half of the units in easy text, 9 GB | 27 | 35 |
| The same with a 3-bit file, 6.2 GB | 34 | 45 |

**One job, four lanes with 8 guesses each**

| Step | Words/s |
|---|---|
| Today | 36 (measured 35) |
| With 10 GB per round | 48 [G] |
| With 6.2 GB and the hidden helper | 84 [G] |

So 60 is within reach for one *job*, if its parts can be written side by side. For one single text it isn't.

The retrained helper of idea K would give about half of what the last column promises. The new 3-bit routine opens the row "3-bit file" for the first time.

## 5. Trying to break the best three

**The dial.** The strongest attack: the makers' table is from the previous version, and for the new one they recommend high effort. The new version became so much better in long jobs while writing 2.5 times more, that the words may be the reason. The second attack is my reading of the Together AI paper: the referee was perfect, and two hard tries beat easy-then-hard. For four of the eight models the ladder even cost more. Your 30 jobs were easy, all levels passed nearly all, so they can't show what happens on hard ones. What survives: less time at equal success on routine work, if tests exist. The skill has to come from the race and the way back. There the evidence comes from three groups, none of them with Muse.

**The key.** (1) The big promise is already broken: 15% fewer words instead of 37. That was at the highest effort, on puzzles; on real jobs it may be more or less. Then the free dial does the same. Only a comparison at equal numbers of words can tell, and nobody has published one. (3) A trained version may make the lanes of a race more alike. (4) Refusal while thinking went only 60% of the way (-40.6, yours has -44.3) [M]. That is still so rare that it shouldn't matter. What survives: the key itself works, and it is free.

**Cut, never glue.** The gain of others was small: 1.7 points. A thinking model in the first report even lost 4 points when old results were hidden. The working-set study says what matters is that facts are *present*, so cutting too much is the real danger. And shorthand was tested on question answering, not on code.

**Glass walls.** The file tags may collide exactly here. The best results of others come from maths, with many lanes and big machines. Hogwild! lost its lead on one test when lanes overwrote right answers. If T8 fails, plain lanes without a view of each other remain (35 words/s today), and the race of idea A needs nothing more.

## 6. Dead by tonight

| Idea | Why |
|---|---|
| Contrast dye: read a function after "no flaw" and after "flaw" and compare | 19 of 26 pairs right, 21 were needed. The plain question got 26 [M] |
| Mix a fitting word model into Muse's chances, as file packers do | The best share was zero [M] |
| Stay with your file and heal the scars of the uncensoring | There are no scars worth healing: the difference is about .01 per word [M] |
| Skip attention heads whose gate is shut | No head is ever fully shut: 21 to 26 of 32 are needed for 90% of the effect [M] |
| Restart long thinking | Thinking times have no long tail [M] |
| A shorter word list for the helper | 64,000 of 202,048 words cover only 92 to 96% of your texts [M]; each miss ends a chain of guesses |
| More guesses per round | 64 instead of 16 bring only 16% more words [M] |
| Fast rough pass first, exact pass after | The exact pass still reads everything, so nothing is saved [G] |
| Training only the volume lists with rewards | Failed for others [A] ([PeRL](https://arxiv.org/abs/2512.23165)) |
| A compiler that turns habits into fixed programs | Exists: [TraceCompiler](https://arxiv.org/abs/2608.02680) |
| Pull the coder skill out of the two 3-bit files on your disk | The rounding noise is 40 times larger than the difference [M]. It needs the full-size files, on Kaggle |

## 7. What I could not check

- Some tests are still running or waiting (`research_notes/Night research for smarter Muse/tests.md`, results in `results.md`).
- The busy-unit numbers come from one kind of place in the text.
- Long papers were read through an automatic page summary, some only in part. "Summary only" marks what I didn't open.
- "I found nothing" means a handful of searches, not proof.
- Web search stopped at 00:07: the account had reached its usage limit until 02:40. So whatever came after that is searched less well. The mixing desk, the instrument panel and the race of differently dressed lanes had two to four searches each before.

## 8. Order of work

1. **First, on Kaggle: 40 repair jobs at low effort, four times** (T31, T32). This decides the bet and plays the race at the same time. Keep the names of the solved jobs (T33).
2. **This week in the agent program:** dial with five-step rule, way back with a patch, rules kept word for word, opening book, date out of the start text.
3. **This week in the engine:** the 3-bit routine, the better helper, helper time.
4. **One quiet night on the laptop:** the mixing desk, if T12 gives the slightest sign.
5. **One Kaggle weekend:** the 24-step lesson on your own Muse, in four parts.
6. **Security:** thermometer and guard dog, if T24 and T27 pass. Antibodies after that.
7. **Later, depending on the tests:** the nightly scroll with shorthand, glass walls, and sorted weights as the biggest piece of work.

## Sources

Opened and read, at least the parts used here, unless marked "summary only". Model cards and papers are the authors' own claims.

**About Muse itself**
- [Muse Glimmer 30B: technical report](https://arxiv.org/abs/2610.24628) (version 1.0), [model card of version 1.5](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B), [overview of the 1.5 tests](https://aireiter.com/blog/muse-glimmer-1-5-review-benchmarks)
- [Guide by the maker of your uncensored file](https://atomic.chat/blog/guides/how-to-run-muse-glimmer-1-5-30b-uncensored-locally)
- Versions and add-ons: [Coder393](https://huggingface.co/nerkyor/Muse-Glimmer-1.5-30B-Coder393-EfficientThink), [Concise](https://huggingface.co/detectivevoke/Muse-Glimmer-1.5-30B-Concise), [Pi agent add-on](https://huggingface.co/jamesarslan/Muse-Glimmer-1.5-30B-Pi-Agent-LoRA), [Cyber](https://huggingface.co/sergiogmn/Muse-Glimmer-1.5-30B-Cyber), [3-bit files of ISTA](https://huggingface.co/ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF), [UBTree helper](https://huggingface.co/tlwu/Muse-Glimmer-1.5-30B-UBTree), [Hirundo guard](https://huggingface.co/hirundo-io/activationguard-muse-glimmer-1.5-30b-prompt-injection)

**Effort, races, going back**
- [What effort level should I choose?](https://arxiv.org/abs/2610.34491), [Ares](https://arxiv.org/abs/2603.07915), [Prompt-induced waste](https://arxiv.org/abs/2608.01347)
- [Fail-fast, restart-smart](https://arxiv.org/abs/2608.03222), [Rollback the world, keep the lesson](https://arxiv.org/abs/2609.18304), [Where agents fail](https://arxiv.org/abs/2607.09510)
- [One long run or many short ones](https://arxiv.org/abs/2605.08478), [M1-Parallel](https://arxiv.org/abs/2507.08944), [First Finish Search](https://arxiv.org/abs/2505.18149) (summary only)
- [Doomed from the start](https://arxiv.org/abs/2607.06503) (summary only), [Do agents know when they will fail?](https://arxiv.org/abs/2612.09388), [CoDE-Stop](https://arxiv.org/abs/2604.04930) (summary only), [IdleSpec](https://arxiv.org/abs/2605.22154), [The doorman's paper](https://arxiv.org/abs/2602.09924)

**Notes and memory**
- [Shifting mechanisms](https://arxiv.org/abs/2609.38530), [Position in mixed models](https://arxiv.org/abs/2609.38109), [Thinking outside the box](https://arxiv.org/abs/2609.34049) (tested Muse), [Attention matching](https://arxiv.org/abs/2602.16284), [Cache engineering](https://arxiv.org/abs/2610.28577), [Working set](https://arxiv.org/abs/2608.16630), [InfLLM](https://arxiv.org/abs/2402.04617), [KVLink](https://arxiv.org/abs/2502.16002) (summary only), [Transition Overlap](https://github.com/boyoi/Transition-Overlap) (summary only)
- Lanes: [Hogwild!](https://arxiv.org/abs/2504.06261), [CPT](https://arxiv.org/abs/2605.27030)
- Rules: [Omission constraints](https://arxiv.org/abs/2604.20911), [Governance decay](https://arxiv.org/abs/2606.22528), [Reminders](https://arxiv.org/abs/2603.23530)

**Skill with little or no training**
- [Adapter Thickets](https://arxiv.org/abs/2610.00991), [Neural Thickets](https://arxiv.org/abs/2603.12228), [Evolution strategies at scale](https://arxiv.org/abs/2509.24372) (summary only), [PeRL](https://arxiv.org/abs/2512.23165), [TraceCompiler](https://arxiv.org/abs/2608.02680)

**Security**
- [Models judging vulnerable twins](https://neurips.cc/virtual/2026/178381) (summary only), [A direction for "riskier"](https://arxiv.org/abs/2610.27257), [KNighter](https://arxiv.org/abs/2503.09002), [BugStone](https://arxiv.org/abs/2510.14036) (summary only), [MELON](https://arxiv.org/abs/2502.05174), [The attacker moves second](https://arxiv.org/abs/2510.09023)

**Speed**
- [UBTree](https://arxiv.org/abs/2609.39972), [SoloSpec](https://arxiv.org/abs/2612.23239), [SFMP](https://arxiv.org/abs/2602.01027), [Prox](https://arxiv.org/abs/2607.27591), [DART](https://arxiv.org/abs/2601.22632), [CMPQ](https://arxiv.org/abs/2410.13056), [GRIFFIN](https://arxiv.org/abs/2404.01365), [AutoJudge](https://arxiv.org/abs/2504.20039), [Mirror decoding](https://arxiv.org/abs/2510.13161), [Kairox](https://yuyue.github.io/res/paper/Kairox-OSDI2026.pdf), [DFlash on Intel](https://huggingface.co/blog/ofirzaf/intel-dflash-ptl)

Further links are in the text. All details, also of things that led nowhere: `research_notes/Night research for smarter Muse/notes.md`.
