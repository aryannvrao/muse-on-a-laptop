# Doubt as a switch (29 December 2026, loop round 13)

**In one sentence:** Muse's own opinion never decides which answer is right; it only decides when something from outside (the browser, a fresh second try, a test program) is called in.

## Where it comes from
- Test 49, 201 puzzles, small model [M]: readings below 50% sure are wrong in 96%, readings above 90% are right in only 81%. High sureness is worth little, low sureness is worth a lot.
- Ledger: Muse's opinion as the judge has failed in 11 of 11 ideas; checks from outside worked in 5 of 6. This idea joins the two: opinion as the alarm, the outside as the judge.
- On 23 December the user chose "browsing only when unsure" from a list of ideas. It was never tested.

## Three uses
1. **Facts:** before Muse starts to think about a short factual question, one look of about a second [G] shows whether it knows the answer. If not: look it up (thrifty browser), or say "I don't know" when there is no internet.
2. **Reasoning:** a second, fresh try only after an unsure end. Small model, looked at afterwards, so no proof [M]: +1.7 points (0.2 to 3.5) for 9% more time; always two tries: +2.4 points for 100% more time.
3. **Programs:** tests decide there already, no dial needed.

## What it can bring
- Index 5.1.1 [read 29 December, artificialanalysis.ai/methodology/intelligence-benchmarking]: facts (AA-Omniscience) weigh 15%: 10% right answers, 5% "not made up". Muse: 20.9% right, 66.1% not made up [read, model page].
- Without tools only the 5% part can move: from 66 to 85 would be about +1 point of the index [C]. The right answers do not change: that is knowledge, not honesty.
- For the user it is worth more than that: with the browser a question Muse does not know becomes a right answer instead of an invented one. How often: open, a later test.

## Known
Abstaining by the chance of the answer is known ([2402.13213](https://arxiv.org/abs/2402.13213) for multiple choice, [2512.19920](https://arxiv.org/abs/2512.19920) trains it in). Nothing new is claimed; new for us is the split "low side yes, high side no", measured on our own model.

## Marks
**Test 52, facts, real Muse** (mind/facts.py, 1,000 questions of SimpleQA Verified, exam only), fixed 17:20 before any answer:
- KNOWS WHAT IT DOES NOT KNOW: catches at least 70% of the wrong answers and at most 20% of the right ones, limit chosen on the other half.
- BETTER THAN A SENTENCE: right minus wrong at least 5 points above the plain sentence "If you are not sure, answer only: I don't know.", 95% interval above 0. If only this one fails, the sentence is enough and no dial is built.

**Second try on doubt, real Muse** (judged from the thoughts of test 50), fixed 17:22 before any answer: under 95% sure, at least +3 points with the 95% interval above 0, at most 60% more words, at least 30 problems.

## Where it can fail
- Muse may be sure of its inventions (many large models are). Then the dial catches too few, and the first mark says so.
- The strict marking counts some right answers in other words as wrong; both ways of asking suffer alike.
- Asked without thinking. With thinking Muse knows more and may doubt better or worse; only a second run would show it.

## Result of test 52 (18:41, 1,000 questions, 36 minutes, 32 of 32 marks checked by eye are right) [M]
- **From memory and without thinking Muse gets 6.3% of these hard questions right; 93.6% are invented.**
- KNOWS WHAT IT DOES NOT KNOW: **NO.** With the limit chosen on the other half (the best one for right minus wrong) nearly everything is silenced: 100% of the wrong, 98% of the right. Looked at afterwards: under 20% sure stand 70% of the wrong and 19% of the right answers, so the dial does sort; but even at 60 to 90% sure only 24% are right, at 90 to 100% 2 of 8.
- BETTER THAN A SENTENCE: yes by the letter (+8.9 points, 6.7 to 11.1), but only because it says nothing at all.
- The plain sentence alone: wrong answers 936 -> 113, right ones 63 -> 25.
- **What follows: no dial is built. For names, dates and numbers Muse has to look things up, always, not only when it doubts.** Next test 52b: the app copy with its own browser on 30 of these questions: does it look things up by itself, and how many are right then?
