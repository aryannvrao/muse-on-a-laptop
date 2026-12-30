# The agent program

Source: [`harness/`](../harness), its own manual: [`harness/README.md`](../harness/README.md).

## The reasoning

Most agent programs are written for fast models in a data centre. Here the model reads about 100 to 150 tokens a second and writes 10 to 30. Measured on two recorded jobs, 301 of 304 seconds were *writing*. So the rules are different:

- **Fewer words beat everything else.** Every sentence the model doesn't write is time saved.
- **The history only grows at the end.** Then nothing has to be read twice.
- **Tool results are short**, about 1,300 tokens, with the full text in a file.
- **Rules are few.** Nine small ideas, most of them extra rules, were tested in the same 240 runs. None was shown to help, two probably cost almost 2 points. Its instructions are deliberately short.
- **The program checks, not the model.** Did a test run after the last change? Do the files named in the task exist? Did the last command fail?

## What it can do

| Part | What for | File |
|---|---|---|
| Agent loop | one step at a time, notes against running in circles, checks before finishing | `agent.py` |
| Tools | read, search, edit, run, look up | `tools.py` |
| Safety | three levels (only look, ask first, work freely); risky commands always ask | `safety.py` |
| `compare` | runs old and new version of a changed function on about 300 inputs and shows the shortest difference | `compare.py`, `vary.py` |
| Thrifty browser | asks several open sources, hands over only the passages that fit the question | `browse.py` |
| Open book | reads a folder in advance and keeps the finished reading state; questions then take a third of the time | `book.py` |
| Answer now | one click ends a long thought; the model answers with what it has | `engine.py`, `app.py` |
| Second shift | while you read an answer, a second run does the same job; contradictions are looked up | `shift.py` |
| Lessons | commands that failed in a folder, and what worked instead | `lessons.py` |
| Desktop app | window, side panel, undo, several conversations | `app.py`, `ui/` |
| Phone | send tasks from a chat app; the laptop opens no port | `remote.py` |
| Computer use | windows, keyboard and mouse, with permission | `desk.py` |

## How good is it?

On the same 80 repair jobs it solved 67, a well-known minimal program 69. That is a tie. It needed about 32% less time. **A better program around the model saved time. It did not make the model solve more.** This surprised us and changed the plan: since then, hopes for more intelligence rest on training and on several thoughts at once, not on more rules.

Two exceptions, both with an outside judge: showing the *real* error message after a failed test (38 to 56% repaired, 12 tasks), and the comparison of old and new code.

## Where the time still goes

Out of the same two recorded jobs: thinking before turns that only look at a file 17%, words after the last check 20%, the final answer written twice 7% (since 30 December a confirmed answer is no longer written again), unchanged lines written again 3%. If all of it could be saved, jobs would be 1.9 times as fast. That is the ceiling for further polishing, and the reason why the engine still matters.

## What only real use shows

After hundreds of passing tests, one evening with the real model and one look at the real window found four things (30 December):

| Seen | Cause | Repaired |
|---|---|---|
| "Answer now" took 75 seconds more | the thought ended at once, then the program checked a doubtful name and had the whole answer written again | yes: after that click nothing is checked any more |
| A confirmed answer was written twice | the check asked for "the full answer again" | yes: one word (FINE) is enough, the first answer stands |
| The button could not be seen | it was drawn only together with another feature that is switched off | yes, with a test |
| 28 seconds of looking up an invented example name | the check for doubtful facts can't tell an example from a claim | open |

So before anything is installed: run it once with the real model, and look at the window.

## Ideas that did not work

A longer list of rules, notes about a folder (12% saved, 25% needed), asking the model "is this right?", tidying up the chat, a pinned question near the end of long texts, stopping hopeless tries early. Numbers: [05-experiments.md](05-experiments.md).
