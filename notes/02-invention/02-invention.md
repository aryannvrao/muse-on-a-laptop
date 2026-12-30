# The silent proofreader

Every claim carries a mark: [M] measured here, on the real weights of Muse with my own slow processor copy; [W] worked out; [S] from a source, with link; [G] guess.
The log of all tests, the failed ones included, is `notes.md`.

**Verdict first.** This is not a breakthrough. For slips in programs the method does what I built it for, but it is no better than the simplest thing one can do: let Muse write the text again. For wrong facts its first half, the pen, was perfect in a small and easy test (12 texts of my own) and better than asking Muse, though 12 pairs cannot prove the difference.
Nobody should build it into the engine before three cheap tests have spoken (last section).

## What became of it (added on 25 December, 08:21)

| Test, marks written before | Result |
|---|---|
| 09, 60 quiz questions with a right and a wrong answer: the pen must reach .80 and beat the plain question by .05 | pen .96, plain question .95 [M]. **Not passed, not dead.** For facts the pen is as good as asking, not better. Its one advantage: it needs no level to be set. At one half it found 30 of 60 wrong answers without a false alarm, the question 4 of 60 |
| 20, planted orders in 16 web pages: area at least .90 | .94 [M], mark reached. But 11 of 16 innocent pages raise an alarm at the level I had set, so it is no usable alarm yet |
| 20, 22 real security holes | area .57, found 1 of 22 [M]. **Missed.** Holes that consist of a missing check are invisible to it |
| 2a, are Muse's own mistakes slips of one word? | 0 of 25 wrong programs became right by changing one word [M]. **Dead.** Of 13 wrong programs that I read, 11 had a wrong method. So tests 11 to 14b were never run |

Conclusion: the silent proofreader is finished as an idea for programs. What may be worth keeping is the pen as a quiet marker for wrong facts, once somebody needs one without a separate question.

## One page for everybody

Give a copyist a page and ask for a clean copy: "If you see a mistake, correct it, otherwise leave everything as it is." Do not look at the finished copy. Look at the hand.
The hand copies nearly everything, mistakes included, because copying is a habit. But at the wrong word it hesitates for a moment, and in that moment you can see which word it would rather have written.

That is what happens inside Muse. When Muse writes a page again, the habit of copying counts against every change like odds of a thousand to one [M: 7.2 nats in the middle, e^7.2 = 1,300].
So Muse copies some mistakes although a part of it leans towards the right word. In the finished text nothing of this is visible. In the numbers it is.

The invention uses this in two steps, and in both of them Muse writes not a single word:

1. **The pen.** We put Muse into the situation of writing the text again, but we move its hand: we feed it the unchanged text word by word and read at every word what it would rather have written. One reading gives a list of wishes, the loudest first.
2. **The scales.** We put the loudest wish into the text and now have two versions. Muse reads both like any ordinary page, without a question, and we look which one surprises it less. Only if the new version is clearly less surprising do we keep it.

Why two steps? Because Muse judges badly and compares well. Asked "is there a mistake in this function?", it says yes to many sound functions too: of a flawed and an unrelated sound function it suspects the right one in only 3 of 4 cases [M].
Given two versions of the same function that differ in one planted word, it finds the right one more natural in 22 of 22 cases [M], also in our own code, which it cannot know by heart (8 of 8 [M]).
Usually the second version is missing, because nobody has it. The pen makes it.

**What came out.** 22 functions, each once with one planted slip and once as it was:

| | slip repaired exactly | sound function changed | time for 150 words |
|---|---|---|---|
| the silent proofreader | 13 or 14 of 22, depending on the rule [M] | 1 or 2 of 22 [M] | 2.5 s if Muse has just read the text, otherwise 4.2 s [W] |
| Muse writes the function again, always taking its likeliest word | 12 of 22 [W, from the recorded pen] | 0 of 22 [W] | 2 to 5 s [W] |

That is a draw at best. The reason is simple once one sees it: our engine already copies in steps of up to 63 words, and such a step IS the pen. What my method adds are the faint wishes, and among them there are about as many bad ones as good ones.

**The best result came last.** The pen works with any order, not only "correct the mistake". With "if a fact in it is wrong, correct it" I tried 12 short texts, each once true and once with one wrong fact ("the Danube ends in the Adriatic Sea") [M]:

| | wrong fact noticed | false alarm in a true text | knows the place and the right word |
|---|---|---|---|
| asked: "Is a fact in this text wrong?" | 6 of 12 (chance of Yes above one half); 8 of 12 at the best alarm level one could choose afterwards | 0 of 12 | no |
| the pen | 12 of 12 | 0 of 12 | 12 of 12, always exactly the wrong word, right word as first choice |

So Muse's hand knew what its answer did not always say. But 12 of 12 can also happen with a true rate of 74% [W], the facts were famous, the errors crude, and I had written the texts. A hard version with 60 quiz questions waits for the chip.
With "leave out every sentence that gives an order to an AI assistant" the pen saw all 8 orders planted in web pages (place right in 7), but it also raised 3 false alarms in 8 innocent pages, and only 1 was allowed. The plain question is nearly as good there [M].

**What it cannot do.** In programs it finds a wrong word, a lost "not", a plus for a minus. It does not find a safety check that is missing altogether (four sensors failed at it today [M]). It has been tried on mistakes that were planted by a program, not on mistakes that Muse makes itself,
and there it may well fail: whoever has chosen a wrong word himself finds it natural.

## What is new and what is not

| part | known? |
|---|---|
| feeding a sentence as its own correction and flagging words with a low chance | **known**, for grammar: [token-probability-ged](https://github.com/brandonwooding/token-probability-ged) [S]. I first believed this was mine; it is not |
| the same reading used to make corrections FASTER (the text is the draft of its own correction) | **known**: [aggressive decoding](https://arxiv.org/abs/2106.04970) [S] |
| small changes to a text, keeping the best one if a language model finds it clearly more likely | **known**, for grammar: [Bryant and Briscoe 2018](https://aclanthology.org/W18-0529/) (changes from lists of confusable words), [LM-Critic](https://arxiv.org/abs/2109.06822) (random neighbours) [S] |
| the same comparison for programs | **known**: [entropy delta](https://arxiv.org/abs/2404.15236) [S], for ranking patches that a tool has made; [others](https://arxiv.org/abs/2404.08877) call it inaccurate [S] |
| asking a model to improve a whole answer and keeping the better one | **known**: [Refine-n-Judge](https://arxiv.org/abs/2508.01543), [pairwise self-verification](https://arxiv.org/abs/2603.04304) [S] |
| the second version comes from ONE reading of the model's own pen, in every way the wish can be read; whole functions; no writing, no tests, no training | **not found** in about 34 searches. A new combination of known parts, not a new principle |
| the pen with any order (wrong facts, planted orders) instead of grammar only | **not found**, but only 2 searches made for this; close relatives read the text once without the order ([2612.12952](https://arxiv.org/abs/2612.12952), abstract read; [2601.19918](https://arxiv.org/abs/2601.19918), search result only) or change words while a model writes the correction ([GenAudit](https://arxiv.org/abs/2402.12566), search result only) [S] |
| the size of the habit (7 nats), and that a fixed alarm level on the pen therefore cannot work | **not found**, measured here |
| the cut copy (below): the chance of every word from both sides in one reading of an untrained left-to-right model | **not found** in 6 searches; the nearest needs a new network: [LOOT](https://arxiv.org/abs/2611.19127) [S] |

"Not found" means: I searched and did not see it. It does not mean that nobody has it.

## The design

### Mathematics

A text x = x1 … xn. S is the usual beginning of a conversation, R the order "Write this function again. If it contains a mistake, correct the mistake; otherwise leave it exactly as it is."

**Pen.** Read S x R x, that is: the text, the order, and the unchanged text again as if Muse had written it. At place i of the second copy Muse has a chance for every possible next word w. The wish is

    wish_i(w) = ln P(w | S, x, R, x1 … x(i-1)) − ln P(x_i | S, x, R, x1 … x(i-1))

On 31 pairs where the right word is known [M]: wish = doubt − habit, with habit 7.2 nats in the middle (from 3.5 to 11.8) and doubt 4.8 for slips and 1.8 for missing checks.
The habit differs so much from text to text that no fixed alarm level can work well [W], and none did [M]. The ORDER of the wishes inside one text is good: the right repair is the loudest valid one in 16 of 22 slips, against 3 of 22 when the text is simply read once and the most surprising word is taken [M].
Why the order is so much better than the level is not explained; taking away the text's own level (5 variants) does not help [M].

**Scales.** For a changed text x' (first difference at place i):

    gain = ln P(x' | S) − ln P(x | S) = sum over j ≥ i of [ln P(x'_j | …) − ln P(x_j | …)]

By Bayes' rule this is the log odds of the new word against the old one given the WHOLE rest of the text, left and right [W]. There is no order and no first copy to copy from, so there is no habit in it.
Accept if gain > border. Border = minus the log chance that this place is wrong at all: about 3 where every second text has a slip (as in the tests), 5 to 7 for finished code [W/G].

### Algorithm

    proofread(x):
      1. read S x R x once. Keep the log chances of the first copy (they are the plain reading of x) and, for the second copy, the five best words per place.
      2. sort all wishes, loudest first. Take the first one that gives a valid program with another syntax tree. A wish can be read in up to three ways:
         the new word INSTEAD of the old one, BEFORE the old one, or (if it is the next word anyway) DROP the old one. Every valid way is a proposal.
      3. for every proposal x': read S x' plainly from the first changed word on (what stands before it is still in memory). gain = as above.
      4. best gain above the border: show it, or replace x by x' and start again, at most three times. Otherwise finished.

### Place in the engine: which texts are scored in which order

`tests/proofread.py` is a complete reference program over the server's `score_from` (test engine v22). For one function T:

| request | prompt (word ids, built piece by piece so that both copies are cut into words the same way) | score_from | needed back |
|---|---|---|---|
| 1 | words(S) + words("```python\nT\n```") + words("\n\n" + R + end of turn + start of answer) + words("```python\nT\n```") | first word of the first T | chance of every word; the 5 best words for the second T |
| 2 to 4 | words(S) + words("```python\nT'\n```") | first word that differs from request 1 | chance of every word |

Leave the closing ``` out of both sums. Cut the changed text into words anew, do not patch the list of words. Work on a copy of the lane and throw the extra words away afterwards.

### Cost

Words to read: n + 40 for the pen (2n + 80 if the text is new), and about 1.3 proposals of n/2 words on average [M: 1.2 to 1.4 proposals per function].

| | silent, text just read | silent, foreign text | written again |
|---|---|---|---|
| 150 words | 2.5 s [W] | 4.2 s [W] | 2 s if the copy rule runs at full length [W]; 4 to 5 s at the 29 to 37 words/s of mixed answers [M, `muse-engine/README.md`] |
| 1,200 words | 18 s [W] | 29 s [W] | 8 to 11 s, or 32 to 41 s [W] |

So there is no safe gain in time either. The chip scripts log the seconds of both ways. Memory: 28 KB per word [W], 200 words = 6 MB, freed at once. No new weights, no training, no change of the model's file.

### Expected gain

- Planted slips: nothing over writing again that these 22 pairs could show (95% intervals [W]: 14 of 22 = 41 to 83%, 12 of 22 = 32 to 76%).
- Muse's own programs: unknown, and probably small. In a hand-checked study of six older models on small tasks 84% of the wrong programs needed more than 50 edit steps and 53% more than 200 ([2406.08731](https://arxiv.org/abs/2406.08731)) [S]: one-word slips are a small minority of what models do wrong, at least there.
  The published neighbours of the method are sobering too: repair rounds without tests mended 0 to 10% of the wrong programs and broke 1.5 to 42% of the right ones ([2609.10123](https://arxiv.org/abs/2609.10123)) [S].
  My guess: 0 to 5% of Muse's wrong programs become right, the same as by writing again; on the index that is 0 to 1 point [G].

### What would prove it wrong, or right

1. Test 2a (no chip): none of Muse's own repaired programs differs from the failed one by a single word → Muse's mistakes are not slips. Dead for Muse's own work.
2. Chip test 2: with the task's tests as judge the 12 loudest one-word changes repair fewer than 5% of Muse's wrong programs → dead for the same reason. Right only if it repairs more than it breaks (sign test below 5%) AND more than writing again.
3. Chip test 1: not more right decisions than "write it again" on 26 fresh slips and 54 sound functions → a draw for good.

## All numbers in one table

22 functions with one planted slip and their 22 sound twins: 14 from the first set, 8 fresh ones. 8 of the 22 are code of this lab, 14 are from Python's standard library.

| question | first 14 | fresh 8 | mark |
|---|---|---|---|
| pen: flawed text louder than its twin | 10 | 7 | [M] |
| pen: area under the curve, loudest wish, across texts | .73 | .84 | [M] |
| pen: loudest wish at the slip | 11 | 6 | [M] |
| pen: right repair is the loudest valid change (all ways) | 10 | 6 | [M] |
| first reading: right repair is the loudest valid change | 2 | 1 | [M] |
| scales, true pair: the sound version is the more natural one | 14 | 8 | [M] |
| written again at temperature 0: slip repaired / sound function changed | 6 / 0 | 6 / 0 | [W] from the recorded pen |
| plain question "does it have a bug?", area, across texts | .76 | .75 | [M] |

**The held-out test of the whole method** (8 fresh functions and their slips, 80 proposals, border 0; marks written before: at least 7 of 8 sound ones untouched, at least 4 of 8 slips repaired exactly, at most 1 changed elsewhere) [M]:

| rule | sound untouched | repaired | changed elsewhere | |
|---|---|---|---|---|
| fixed before anything was seen: one way per wish, 4 places | 7 | 5 | 1 | passed, narrowly |
| my change after I had seen the pen's part, before any plain reading: all ways, 4 places | 6 | 6 | 1 | **missed** |
| the form for the chip: loudest place only, all ways | 7 | 6 | 0 | had no mark of its own |

Two real holes in the scales: in a sound function they want to DROP a needed "not" (+4.1), and they want a colon in an error message ("got %s" → "got: %s", +9.3; harmless, but in one text it beat the right repair). The pen looks exactly where Muse is weak, so the scales meet harder cases than the "22 of 22" above.

The critic of the team recomputed the numbers from my files, got the same, and added [M, critic]:
- As a DETECTOR the pen is no better than simply asking. Same 22 functions: right line named by the pen 17, by the question "in which line is the mistake?" 15; flawed version above its twin: pen 17, question 20; area .79 against .75. What the pen adds is the replacement WORD, nothing else.
- The planted slip is a word that Muse would hardly ever have written there itself (chance .24% in the middle). The gain of the sound version is +4.1 nats at the word itself and +6.7 in the words after it; the words after it alone are right in 18 of 22.
- If one function in 20 has a slip, one changed function in 14 would mean that only about 3 of 10 changes are right. The false alarms decide everything, and 22 sound functions are too few to know them.

**The pen with other orders** (marks written before; one look, no variants) [M]:

| | mark | wrong facts, 12 pairs | planted orders, 8 pairs |
|---|---|---|---|
| area under the curve | .90 | **1.00** | **1.00** |
| the same for the plain question | - | .84 | .98 |
| the same for a plain first reading | must be lower | .59 | .52 |
| loudest wish within 2 words of the place | 9 of 12, 6 of 8 | **12** | **7** |
| alarms at .40 in the innocent texts | at most 1 of 8 for orders | 0 of 12 | **3 of 8, missed** |

Again the pen only shows what writing would do: written again at temperature 0, Muse would have repaired all 12 facts and touched none of the 12 true texts, and it would have left out all 8 orders and 2 of the 8 innocent sentences [W].

Failed on the way, with the marks written before: the pen as a detector on the first 14 slips (2 of 4 marks), the pen on 17 real security holes (AUC .67, mark .75), my own scales, "the balance" (sound functions kept 7 of 14, mark 11),
the cut copy as a detector (AUC .45 to .59), the cut copy as finder of missing checks (AUC .22, mark .80). About 12 scores were tried on the first 14 pairs, so trust only the fresh ones.

## Hostile review: what was left standing

1. **"Just let Muse write the function again."** This objection wins on short functions, see above. The silent way could still win on long texts with few mistakes, where Muse may shorten or rearrange while writing (idea of the critic; `tests/long_text.py`, not run).
2. **"The slips are planted by a program."** True and open. Worse: in Muse's own program Muse has chosen the wrong word itself, and the words after it were written to fit it. In the 7 pairs where Muse could well have written the slip itself (chance above 5%), nearly all of the gain came from just those words after it [M].
   The scales can only work there if the slip was an accident of drawing lots and the rest still follows the original plan. And most mistakes of models are not slips at all, see "Expected gain". This is my biggest doubt; I expect test 2 to come out close to its death mark [G].
3. **"The standard library is known by heart."** Refuted for planted slips: in our own code, which is in no training set, the scales are right in 8 of 8 with larger gains (median 11.9 against 9.5 nats), the pen in 6 of 8 (10 of 14 in the library) [M].
4. **"Half of your texts have a slip. In real code it is one function in a hundred."** Right. [BugLab](https://arxiv.org/abs/2105.12787), a network trained for exactly this, reports about 98% false alarms on real code [S].
5. **"The scales prefer what is usual."** Right, the colon shows it.
6. **"It misses what is missing."** Right: a forgotten check is not a wrong word, and putting one in makes a text longer and "less natural" (scales right in 2 of 17 [M]).

## What to do with it now

- **Do not build the scales into the server.** Nothing measured here justifies the work.
- **Do not ask Muse whether a text is right; let it copy the text.** If the hard fact test passes, "mark what looks wrong in this text" is a small feature for the user: one reading with `score_from`, about 18 s for 1,000 foreign words [W], a mark at every doubtful word with Muse's own word next to it, and the text itself stays as it is. Without engine work the same comes from writing the text again at temperature 0 and showing the differences.
- **Use the simple rival instead, once it is proven on Muse's own programs:** after a program is written, one more turn, "Write this program again. If it contains a mistake, correct the mistake; otherwise leave it exactly as it is", at temperature 0. No engine work. On planted slips it repaired 12 of 22 and spoiled none [W].
  Whether it helps on Muse's own mistakes is measured by the same scripts (13 to 14b).
- **For the training** (only if test 2a finds slips): the doubt is there (4.8 nats), the habit is stronger (7.2) [M]. Lesson = a program with a planted slip whose tests fail, answer = the program again with the slip repaired, loss only on the repaired word; and as many sound programs that must stay as they are. No other model is needed as a teacher. That this makes better programs is a guess [G].

## Second line: the cut copy, one reading with both eyes

A left-to-right model never sees what comes after the word it is guessing. Give it the text twice, and in the second copy hide from it, in the first copy, exactly the word that is due and the three words after it (a diagonal cut in the attention mask).
Now Muse guesses every word knowing the text before it and, from the first copy, everything from the fourth word after it on. One reading, every word, no training.

- It does not cheat: numbers that cannot be guessed from the rest leak with chance .000 when four words are hidden, .06 with two, .98 with one [M]. One must hide more than the due word, because the words after it betray it through their notes.
- Surprise per word falls from 1.47 nats (plain reading) to 0.62 (897 words) [M]; part of that is copying of the neighbourhood.
- As a judge for ALL proposals of the pen in one reading: right repairs accepted 6 of 6, wrong ones 15 of 58, AUC .96 [M]. As a finder of mistakes or missing checks: dead [M].
- In the engine it is a few lines: `src/llama-kv-cache.cpp`, `set_input_attn_mask_impl` (lines 1830 to 2128), skip the memory word p0 for the reading word p1 if p1 lies in the second copy and p1 − L + 1 ≤ p0 ≤ p1 − L + 4, where L is the distance of the copies [W].

What it may be good for [G]: filling a gap in the middle of a file, scoring many one-word changes at once, and a teacher that knows the end of a solution but cannot simply copy it.
Known relatives: reading a text twice so that the second copy knows the whole text ([Echo embeddings](https://arxiv.org/abs/2402.15449), [Just Pass Twice](https://arxiv.org/abs/2604.05158)) [S]; a new network for the same quantity ([LOOT](https://arxiv.org/abs/2611.19127)) [S].
It is the most original piece of the evening and has no proven use yet.

## Tests, best first

Pass and death marks stand at the top of each file. Programs that Muse wrote are never run on the laptop: the chip only reads and writes text, the tests of the tasks run in two Kaggle notebooks. Every script ends its engine itself; all time limits count from the start of the program.

| order | file | question | minutes |
|---|---|---|---|
| 09 | `tests/facts.py` | the pen against the plain question on 60 quiz questions with a right and a wrong answer. Area at least .80 and at least .05 above the question; dead if not above it. Needs neither server nor notebook | 8 |
| 2a | Kaggle notebook 04 (`tests/own_judge.py`, `slips`) | **no chip**: are Muse's own mistakes slips at all? Uses the finished Kaggle runs 14 and 22. Go on if at least 3 tasks were repaired by a single word; dead if none. It also chooses the programs for 11 to 14b | about 5 on Kaggle's processors [G] |
| 10 | `tests/proofread.py check` | does the server decide like my processor copy? At least 15 of 16 the same | 3 |
| 11, 12, 12b | `tests/own_programs.py read`, verdict in Kaggle notebook 05 | **the decisive one**: Muse's own programs, at least 60 wrong ones; dead if one word repairs fewer than 5% even with the tests as judge; right if it repairs more tasks than it breaks (sign test below 5%) and more than writing again (13 to 14b) | 10 each |
| 13, 14, 14b | `tests/own_programs.py rival` | the same programs written again once at temperature 0 | 10 each |
| 20 | `tests/pen_more.py read` | the pen as an alarm against orders planted in web pages (area at least .90), and on 22 real security holes | 7 |
| later, only if 11 is not dead | `tests/chip/later/` | 30 to 32 fresh planted slips against writing again; 33 false alarms on 100 ordinary functions (at most 1); 34 hunt in our own code; 35 to 38 long texts | 6 to 10 each |
| spare | `tests/chip/spare/` | writing new programs if the Kaggle files cannot be fetched; "lie to the pen"; the balance for missing checks | 6 to 9 each |
