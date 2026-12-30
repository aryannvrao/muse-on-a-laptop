# Why each idea could fail, and the fix (27 December, 13:12)
**Newer: `reports/Lessons so far.md` and `ledger.jsonl` (29 December). Settled since then:** recordings repeat (29a: 81%), partial marks are dead, the first valid training test (43d) gains by finishing sooner.
| Idea | Why it could fail | Sign | Fix |
|---|---|---|---|
| Self-improvement loop | Muse is too weak to find good changes; every model improves, stronger ones find better changes (2612.06167) | fewer than 1 in 10 proposals proven | the AI assistant's changes compete as a third improver (built, `extra`); failed and good run of one job side by side (built; comparing helped in 2608.07645) |
| | keeps noise: keep-or-not lay within the noise in 2612.29132 | winner loses on new jobs | same forks for both, second proof on new jobs, only that number counts (built) |
| | recordings do not repeat | 29a below 80% | repair the causes (clock, order, temp names) before any round |
| | learns the exam by heart | gain at the forks, none on new jobs | 120 new jobs from 48 other packages (31a), no job names in changes (built); later terminal tasks, another kind of work |
| | gains run dry | meter below 1 | harder tasks and training, not more rounds |
| | about 1 round per 8 GPU hours | fewer than 3 rounds a week | dry play on processors, drop changes that meet under 2 runs (built) |
| | 11 safety tests with Windows paths fail on Linux from the start, so Kaggle cannot see a change that harms them | - | safety code is locked (built); before any install: read the difference, all tests on Windows, the user's yes |
| Right/wrong pairs | too few pairs (161 gave +1.7 points in 2606.23112) | under 300 | terminal tasks as second source; no training below the mark |
| | one result says little about one move (model: a third of the pairs would name the wrong move, 70 pairs instead of 300) | few pairs | learn from whole runs with a mark against the others (built 27 Dec, terminal-practice.md) |
| | learns length instead of quality | right answers differ in length from wrong ones | pairs of similar length (rule in trial.py: at most 2.5 times), averages balanced, words measured in the exam |
| | forgets other things | exam down more than 1 point | low rate 1e-5, exam before and after, strength can be turned down |
| | strong base gains little (TMax +4 and -2) | under +2 on unseen tasks | stop after the first trial, about 6 A100 hours |
| Terminal practice | rooms without /proc, tasks broken | 30a below 60% | **settled: 59 of 60 usable (98%)** |
| | tasks written by a model, unlike real work | gain there, none in 28b's terminal jobs | those 10 jobs stay the judge, never training |
| Melting the add-ons | another draw of the rounding | exam differs from today | exam before use, old file stays |
| Security library | false alarms, more words | over 3 points more false alarms | marks in security-library.md |
| All of it | our exam is easier than the index | +9 in ours, unknown there | read 28b first; one public test in the standard harness before any claim |
| All of it | Kaggle's queue | no start in 2 hours | questions-only runs on Colab (24b-colab); programs of Muse stay on Kaggle |
| All of it | our Linux lab differs from the app: `compare` failed there at every call until 27 December, unnoticed | a tool that fails in every run | all tests of the harness on Kaggle before each measurement (31c), not only on the laptop |
**Not to expect:** the best model of all sizes. Possible: the best uncensored one that runs on a laptop like this, in coding and terminal work; whether it is, only a public test can show.
