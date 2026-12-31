# Idea 73: the size ladder (30 December 2026, 23:25; an idea with a first hint, nothing proven)

**The loss behind it.** Tonight's practice: Muse alone solved 82% of the thoughts on 10 problems without a big number, but 50% on 20 problems with a number of 50 or more in the text (n small, only a hint). About half of all our problems have such a number (664 of 1,270). For many of them a program computes the answer directly. What stays difficult is the rest: the size is far too big to try (a 2004 x 2004 grid, 2017 dinner guests, a set up to 1000), and Muse does not yet see the rule.

**The idea.** Climb a ladder: solve the same question by brute force for size 1, 2, 3, ... until it takes too long, look at the row of answers, guess the rule, check it on one more size, then answer for the big size. A small tool could do the dull half: run f(1), f(2), ... for some seconds and look for a rule in the numbers by itself (polynomials with a period, recurrences, sums of known number functions), with the count of values that were NOT used for finding the rule.

**What exists already.** Asking a model to enumerate small cases before it guesses: [Enumerate-Conjecture-Prove](https://arxiv.org/abs/2505.18492), 14.5% -> 45.1% right answers with a small model without long thoughts (gpt-4.1-mini). Finding rules in number rows is old (computer algebra programs, the OEIS). So nothing here is new by itself. New for us would be the automatic rule finder inside an agent program for a small local model.

**Why it is not built yet.** Muse already climbs by itself sometimes: for the set problem (omni/3659) its first program tried n = 1 to 20 on its own. So first the measurement: which problems does Muse still fail WITH the machine and several rounds?

**Test, with the free cards from 2 January (row 56 of the queue):**
1. WHOLE SYSTEM: 120 fresh problems of the learn part, our agent program as in the app, tools on, no web, at most 24,000 words. Counts: right; does Muse try small sizes; share of the failures that have a size to climb.
2. Only if at least 20% of the failures have such a size and Muse did not climb there: build the tool and repeat those problems with and without it. PASS: at least +10 points on them, 95% interval without 0, nothing lost on the others.
