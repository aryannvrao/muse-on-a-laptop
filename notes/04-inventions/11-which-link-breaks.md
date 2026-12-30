# Which link breaks? (28 December, loop round 4)

Nothing here has run on Muse yet. [M] = measured on Muse's real practice, [S] = simulated, [O] = from outside work.

## Attack on "the key points" (round 2)
1. **Its first half needs no explanation.** Demanding the answer at several places of an unfinished thought and testing it finds "Muse could have let go here" by proof, not by opinion. Tonight's training already contains such demands (demand.py). The explanation only saves some of them.
2. **Its second half could hardly pass its own mark [S].** On problems solved in 5 of 100 tries, 250 words move the outcome too little: best against worst branches +1 to +6 points in most settings, the mark is +10. Changed before any run: branches of 600 words, thoughts of problems that Muse sometimes solves come first. The marks stay.
3. **It guesses the illness.** It teaches finding the idea. Whether finding is what fails was only my rough reading of 27 thoughts.
4. Matching the rare words of the explanation with the first 16,000 letters of the thought does not tell right from failed tries: 60 of 100 pairs, 50 = chance, only 20 pairs [M]. A cheap marker by words is out.

**What today's practice costs [M]:** 43 problems, 171 tries, 1.67 million words, 13 problems with right and failed tries: about 129,000 words per useful problem. A third of all words goes into 9 problems that were never solved and teach nothing.

## The idea: the same words under two labels
To solve a problem Muse must FIND the idea, TRUST it and BUILD the program. Each problem is given three times under the rule of the app:

| | what Muse gets |
|---|---|
| alone | the problem |
| maybe | + the official explanation, called "a note from another contestant, it may be right or wrong" |
| official | + the very same words, called the official explanation |

The words do not change, only the label, so the gap between the last two is doubt and nothing else. All failures split without a rest:
- finding = maybe - alone
- trusting = official - maybe
- building = 100 - official

**Mark, fixed before any run:** a link is the leak if it is the largest in at least 80% of 4,000 draws and costs at least 10 points. Else nothing is decided.

| leak | next lessons |
|---|---|
| finding | the turns of key.py: better and worse next steps |
| trusting | right and wrong notes under "may be right or wrong", so that Muse learns to judge an idea, not to believe everything |
| building | right and wrong programs for problems whose explanation is given |

**How sure is the rule [S], 45 problems, one try each:** building 45 of 65 lost points: named in 93%. Finding 40 of 65: 82%. Trusting 35 of 65: 52%, wrong link 1%. Two links almost equal (25 and 30): undecided in 65%.

## What others found [O]
- [2507.00711](https://arxiv.org/abs/2507.00711): thinking models often ignore a correct solution put into their thoughts (early evidence, mathematics).
- [2601.11332](https://arxiv.org/abs/2601.11332): with a good written explanation GPT-OSS-20B goes from 33.7 to 47.0% on 83 contest problems. So more than half stays unsolved even with the idea: building may be a large link.
- [2501.18585](https://arxiv.org/abs/2501.18585): models drop promising ideas too early.
- Two short searches found no test with the same words under two labels. That is not proof that nobody did it.

## Limits
- "May be right or wrong" is somebody else's idea. Muse may doubt its own ideas more or less than that.
- An explanation can be hard to read or leave steps out; that counts as building here.
- It is a diagnosis. It makes nothing smarter by itself; it decides what the next 40 units teach.

## Built
training/ladder/links.py, test_links.py (4 tests with a stand-in), first part of notebook 45. About 60 minutes on a big card, without needing the thoughts of 44. key.py follows only if 44's thoughts are there and building is not the leak.
