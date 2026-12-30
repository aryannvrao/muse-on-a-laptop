# The open book (29 December 2026, out of round 11's failure)

## Where it comes from
The notes of the second shift saved only 12%. The numbers said why: 63 of the 105 seconds per question are reading, and Muse opens the file anyway to be sure. So: do not shorten the folder, read ALL of it beforehand and keep the finished reading state in a file.

## Why Muse of all models
39 of its 52 layers see only the last 2,048 words; only 13 far layers keep the long text. So a text of 59,371 words costs little memory (state file 728 MB) and slows writing only somewhat (about 10 instead of 14 words a second, to be measured properly).

## Known and new
Known in general: cache-augmented generation (arXiv 2412.15605): put the whole knowledge into the context and reuse the computed cache. New here at most: made in idle time by a laptop agent, tied to the state of the files, on a model whose layers make it cheap. Not a new principle.

## Result [M], `muse-harness/bench/book_bench.py`, 02:23 to 02:40, real Muse, marks fixed before
| 24 questions about 12 files | right | words read | words written | steps | seconds (calculated) |
|---|---|---|---|---|---|
| as today (mean of two blind tries) | 21.5 | 6,275 | 597 | 4.3 | 105 |
| open book | 23 | 67 | 223 | 1.0 | 17 (measured 24) |

HELPS, FIVE TIMES by the mark (6.1 times). Reading the folder took 430 seconds once, bringing the state back 0.9 seconds. It pays after about five questions, or at once when the reading happens in idle time.

**The clock says THREE times, not five or six [M]** (02:41 to 02:54, every third question, 8 in all, both ways with one lane): today's way 91 s, open book 30 s = 3.0 times; right 7 of 8 today's way. The mark was fixed on calculated seconds and is formally passed, but the calculation flattered the book: writing after 59,000 words is slower than assumed (24 s measured against 17 calculated), and today's way took 91 s on the clock, not 105. Use 3 as the number everywhere.
My own test suites ran beside questions 3, 6 and 9. Expected from the five quiet questions: 115, 41 and 127 s; measured 121, 42 and 136 s. So at most about 6% on these three, and the factor stays at about 3.

## What it does not show
- More right answers (23 against 21.5) are within chance.
- Only questions about a folder that fits: about 60,000 words here, perhaps 130,000 with a conversation of 196,608. No changing of files, no larger folders.
- A changed file makes the state old: the app must compare the files and give the new text of changed ones after the book.
