# THE NODDING TEACHER (round 15, 29 December, marks written 19:15, before the first thought was learned from)

**Criticism of what we did so far.** Every lesson until now said one thing about a whole thought of thousands of words: right or wrong. And 9 of 10 of those lessons only taught handing in on time (log, 17:57). A pair also needs a right AND a wrong try on the same problem, so problems Muse never solves teach nothing. The click lessons (test 51) looked only at single places and found nothing to teach.

**The idea.** A teacher that stands beside Muse while it thinks and nods or shakes its head after every passage.
1. Every 150 words a side question, computed in the same pass as the learning: "and if you had to answer now?" V = chance of the RIGHT answer. The key is known, so nobody has to judge.
2. V alone is a bad teacher: it nearly always rises a little, so it would praise everything. So a small curve, fitted to all readings so far, says what V means for the END: from V, from how often the other thoughts on this problem were right, and from the room that is left. U = expected success from here. At the end U is the truth.
3. A passage is paid by the rise of U behind it, and it hands back 70% to the passage before, which prepared it. Praise and blame add up to end minus beginning: talking Muse into nice-looking steps gains nothing.
4. Every word also gets a small plain weight (anchor .05): these are Muse's own words, so it pulls nowhere at first and pulls back when the learning drifts away.
One thought gives about 20 signals instead of one, also on problems Muse never solves (from 1% to 10% is a nod too), and costs one reading instead of 2.25.

**Relatives [read 29 December, tables by a reader program]:** [PACR](https://arxiv.org/abs/2510.22255) pays every step the rise of the log chance of the right answer, 90% ordinary reward + 10% this one: +2.5 to +3.0 points over the ordinary reward (MATH and others, 1.5B to 7B models), no test without the ordinary reward. [Step-wise marginal information gain](https://arxiv.org/abs/2602.01034) pays only new record highs: 58.0 -> 60.5 on MATH (3B); without the final reward slightly worse than the ordinary one (63.0 against 63.9). Its check on GSM8K: chance of the right answer against real success from there, rank correlation .62, at the end .83. [IGPO](https://arxiv.org/abs/2510.14967) does it for the turns of a search agent. All with thousands of tries and rented cards. **What we add (not found in those three; not searched further): the curve that turns V into expected success, so that the signal has no drift, and doing it in one pass, layer by layer, at home.**

**Marks for the first night (home/school.py, real Muse, about 120 thoughts of at most 3,000 words on 30 problems, every third problem kept back)**
- LEARNS: on the problems kept back good passages became likelier than bad ones: evidence above 0 with t of 2 or more. Under 1 after 500 thoughts in all: dead.
- HARMLESS: thoughts on problems kept back become at most .02 per word unlikelier.
- SMARTER: only an exam on fresh problems (home/exam.py): 3 points or more with the 95% interval above 0. Not to be expected from one night: 120 thoughts are few, the papers use tens of thousands.

**Where it can fail**
- V may hang on the wording of a passage instead of its thought. Then the nods are noise.
- Clicks may be luck: the same passage written again might not help. Then nothing carries over to other problems, and the evidence stays at 0.
- Too few thoughts. A night at home gives 100 to 250. Kaggle's free cards from Saturday give more.
