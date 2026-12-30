# Muse on a laptop

Making a 28-billion-weight open model faster, more useful and, that is the hard part, smarter on one laptop with a built-in graphics chip. No server, almost no budget, everything measured, including what failed.

The model is an uncensored version of Muse Glimmer 1.5 30B in a 4-bit file of 15 GB. The laptop has an Intel Core Ultra 9 285H with an Arc 140T graphics chip and 32 GB of memory.

**Status: work in progress, 22 to 30 December 2026.** Speed and tools are far better than at the start. Nothing has been proven yet to make the model think better on hard problems. That sentence stays here until an exam says otherwise.

## What was measured

| What | Before | After | How it was measured |
|---|---|---|---|
| Writing new text | 6.3 tokens/s | 12.7 to 13.4 | 8 prompts, one run each, own engine against LM Studio 2.89 |
| Repeating code or data | 11.8 tokens/s | 28 to 37 | same 8 prompts |
| Reading on in a chat of 57,000 tokens | 56 tokens/s | 112 | same chat, engine v24 against v25 |
| Four conversations at once | 1 × | 2.2 × the words | real thinking tasks |
| Questions about a folder of files | 91 s | 30 s | 24 questions, 23 right with the "open book" |
| Real repair jobs, own agent program against [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) | 69 of 80 solved | 67 of 80, about 32% less time | same model, same tasks |
| Failed tasks repaired once the real error message is shown | 38% | 56% | 12 tasks only, so a rough number |
| Training the model on the laptop itself | not possible | 35 words/s with 6.3 GB | same probabilities as the engine; no finished lesson yet |

**Not reached:** 60 tokens/s in a single chat (our estimate for this laptop's memory is 35 to 45 at best), a score of 66 on the Artificial Analysis index (the published model has 31), and any proven gain in thinking.

## What is in here

| Folder | Content |
|---|---|
| [docs/01-story.md](docs/01-story.md) | **Start here.** The whole way from the first day: what we wanted, what we thought, what came out, what we decided |
| [docs/02-engine.md](docs/02-engine.md) | Why the model was slow on this chip and what the own engine does differently |
| [docs/03-harness.md](docs/03-harness.md) | The agent program: tools, safety, memory, and why it looks the way it does |
| [docs/04-training.md](docs/04-training.md) | Every way of training that was tried, and how a 28-billion model learns on a laptop |
| [docs/05-experiments.md](docs/05-experiments.md) | All 72 tested ideas with their numbers, 39 dead ones included |
| [docs/06-how-we-decide.md](docs/06-how-we-decide.md) | The rules for testing, and the mistakes that led to them |
| [docs/07-open-questions.md](docs/07-open-questions.md) | What is running, what comes next, what would prove us wrong |
| [notes/](notes) | The original working notes in order: plans, doubts, dead ends, the team's board, the log |
| [engine/](engine), [harness/](harness), [training/](training), [analysis/](analysis) | The source code |

## Three findings worth a look even if you don't have this laptop

1. **The model's weak spot was finishing, not being wrong.** On hard contest problems 75 of 115 answers were cut off at the word limit. In a closer look at a small model, 67 of 74 "failed" thoughts already contained the right answer. A score can rise by 17 points only because the model hands in on time. So every exam here asks both sides for an answer at the limit.
2. **Ideas work when something outside the model decides.** Tests, programs, contradictions and "finished or not" helped. Ideas that trusted the model's own opinion about its work failed in 12 of 13 cases, and the last one has no verdict yet.
3. **A 28-billion model can be trained with 6.3 GB.** Layer by layer from the same 4-bit file that answers questions, forwards and backwards, on a laptop chip. Slow, but it runs at home. See [docs/04-training.md](docs/04-training.md).

## Reading the numbers

*Tokens* and *words* mean the same thing here: the pieces a model reads and writes. **[M]** is measured on this model, **[A]** is another author's claim, **[C]** or **[W]** is calculated, **[G]** is a guess. "+2.7 (−2.2 to +7.6)" gives a 95% interval; if it contains 0, nothing is proven.

## About the notes

This is the project of one person with one laptop. AI assistants did much of the reading, coding and testing; "the AI assistant", "inventor", "critic" and "coordinator" in the notes are such helpers, "the user" is the owner of the project. The notes are the originals with private details taken out, so they contain wrong turns and corrections. Where a note and a page in `docs/` disagree, the page is newer.

## Running it

The code was written for one machine and is published to be read and reused, not as a finished product. Paths have to be adapted. `engine/` needs llama.cpp b13614, the Intel oneAPI compiler and an Arc graphics chip. `harness/` needs Python 3.12 or newer and a running llama.cpp server. `harness/tests` runs without a model: `python -m pytest harness/tests/test_app.py harness/tests/test_parts.py`.

The engine patches change [llama.cpp](https://github.com/ggml-org/llama.cpp), which is under the MIT licence (see `engine/LICENSE-llama.cpp`). The model files are not included. The model itself has its own licence from its makers.

## Licence

Not chosen yet for our own code and notes. The changed parts of llama.cpp stay under its MIT licence.
