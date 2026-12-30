# THE ROUNDS: a loop that improves itself, with something new in every round (29 December, marks written 20:45, before any run)

The user, 20:32: (…)

**Criticism of the loop so far** (automatic-loop.md): one round took a week, needed the scarce A100, and nobody had ever seen a second round gain anything. A loop that eats only its own output runs dry. And its way of learning was fixed by me, so it could never learn to learn.

**One round (home/rounds.py)**
1. PRACTISE: new problems, never seen, near the level it solves half the time (it climbs).
2. NEW INFO, three kinds, every round:
   a. a kind of problem it has never practised joins in;
   b. problems it failed in every try come back once with the answer given ("the answer is X, find out why"). What it finds is learned WITHOUT the answer in the question. So knowledge from outside enters (for Muse: the human solutions of Omni-MATH);
   c. the loop's own finding: see 4.
3. LEARN from its own thoughts, the nodding teacher (invention-nodding-teacher.md).
4. LEARN TO LEARN: two recipes learn from the same thoughts, the best one so far and a changed one (rate, share handed back, distance of the nods, share of answered problems). The better one on a small fresh check goes on, and its recipe with it.
5. KEEP the new version only if it is not worse than the old one on that check. Write one line into the diary. Go on.

**Where it runs:** first a small model (Qwen3-1.7B) on a cheap card (L4, 2.7 units an hour, about 2,000 words a second [G]), because there a round takes an hour, not a week. If the rounds go on gaining there, Muse gets the same loop: at home at night, on Kaggle from Saturday.

**Marks (test 54, small model; every version that is kept sits the same exam of up to 1,350 fresh puzzles, which never chooses anything; every thought is asked for its answer at the limit)**
Made sharper on 30 December, 05:50, before any run: the invented learner showed that kinds which join later would have counted as "the loop goes on", and hidden the gain of round 1.
- ROUND 1 GAINS: +3 points or more, 95% interval above 0, on the three kinds of round 1.
- THE LOOP GOES ON: on the SAME three kinds the last version is above the first kept one by +3 or more, interval above 0, after at least 3 rounds. **This is the question.** If not: learning works once, but it is no loop.
- LEARNS TO LEARN: not judged in this run (the changed recipe would win half of the rounds by luck). If the loop goes on: last recipe against first recipe on the same thoughts.
- CARRIES: kinds that never joined: +2 or more, interval above 0.
- VALID: first model between 20 and 80%.

**Where it can fail:** the small check picks by luck (400 puzzles see only 5 points or more); the gain is only shorter thinking (words are shown beside every number); given answers teach guessing (watched: thoughts whose last nod comes without steps before it); one kind forgets while another learns (shown per kind).

**Cards:** at most one request an hour and 8 a day (brake in colab_run.py). On 29 December at 20:33 the eight of the day were used up until 05:24, so the big training 47w keeps its place at 05:26; the loop asks for an L4 one hour later if the A100 is refused.
