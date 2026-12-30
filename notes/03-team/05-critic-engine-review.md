# Engine review, 24 December (critic)

Read: `muse_wide.hpp`, the change in `mmvq.cpp`, the scoring change in `tools/server` (against `keep/server.v19`), and their tests.
Nothing here ran on the chip. "Replay" means a small model of the bookkeeping without weights.

## 1. New reading routine (muse_wide): holds by reading and replay
`wide_index_check.py` follows every address for 5 tile shapes and 33 to 256 columns: each result is written once, from the right block and scale, in the same order as the old routine.
Open: "same bits" also depends on the compiler. Only the test in the engine (difference exactly 0) decides that.
Limit: the engine reads at most 128 columns per pass, so gains measured at 256 columns do not count for daily use.

## 2. Scoring words of a finished text (score_from)
| finding | when it bites | how sure | state |
|---|---|---|---|
| A paused request keeps old places in `score_batch`: engine stops, loops or gives wrong numbers | 2 or more conversations AND shared memory full | sure by reading; in the replay with many forced pauses 1,509 of 3,000 cases wrong, 0 of 3,000 with the repair | repaired in v22; chip tests 03 (v21, should fail) and 04 (v22, must pass) |
| `GGML_ASSERT` in `take_scores` ends the whole engine | any missing output | sure | v22: only the running requests fail |
| Checkpoints of a scored text push out those of the chat | long chat plus scoring | by reading | v22: none while scoring |
| Scoring another text in the only conversation throws the saved chat away | daily use with one lane | by reading | open: score only texts that continue the chat, or save the state first |
| `/v1/chat/completions` accepts `score_from` and silently drops the result | wrong use | by reading | open, harmless |
| Embedding mode does not check `score_from` | not used here | by reading | open, harmless |

Right by reading and in the replay (3,000 of 3,000 cases each with 65, 129 and 257 outputs): which word a score belongs to, last word, halved batches, several conversations without a pause.
Right by reading only: cancelled requests, reuse of saved text, sliding window.

`MUSE_SCORE` [worked out, not measured]: with the ngram helper there are already 65 outputs, so values up to 65 change nothing. 129 fills a pass of 128 columns. 256 is not faster and doubles the output buffer.

## 3. The tests
| test | notices a wrong result? | timing fair? |
|---|---|---|
| `widet.cpp` | yes, compares all bits | differences under about 5% mean nothing (2 or 3 repeats); the engine's old path joins small matrices, the test does not, so gains on small matrices look too large |
| `twot.cpp` | yes, compares all bits | yes; "best of all" picks the winner after the race, a small advantage |
| `wide_try.py` | yes, only a difference of exactly 0 passes | yes, old-new-new-old order |
| `score_try.py` | yes for one conversation (14 places compared) | not a speed test. "Writing is as before" can give a false alarm through rounding |
| `tonight_queue4.sh` | - | order is right. An outer time limit leaves an engine behind that blocks the night (tried with a harmless program), so limits inside each script must come first |
