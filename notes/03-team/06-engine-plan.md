# Speed plan, 24 December 2026, with the chip results of 25 December

Marks: [M] measured here, [W] worked out from code and measured numbers, [S] from a source (links at the end), [G] guess.
Nothing in this plan has run on the chip yet unless it says [M].

## Calculated against measured (test engine v23, scripts 22 and 23, 25 December)

| Patch | Calculated per round | Measured | Mark |
|---|---|---|---|
| 01 keep the graph | 3 to 5 ms [G] | 0.00 ms | **dead**, taken out |
| 02 loads ahead | 8.5 ms (4.2 helper, 4.2 Muse) | 3.67 ms (helper 3.38, Muse with start 0.67) | 4 ms: **missed the mark, kept because it is exact and costs nothing** |
| 03 joined small steps | 4.0 ms | 4.89 ms, standard error 0.18, four starts | new mark of 2 ms: passed (the old one, 25 us per norm step, was missed) |
| all three | 15.5 to 17.5 ms | 8.90 ms: 258.6 to 249.8 ms, 20.28 to 21.00 words/s, +3.6% | 10 ms: missed |

**Why only half came out:** I calculated patch 02 as if Muse scored 16 columns in every round, but a round of the test carried 11.7 guesses on average [M], so most rounds probably had 8 columns, where loading ahead gains 1.04x instead of 1.33x, or 32, where it is off. Patch 01 was a guess without any measurement, and it could keep only about 18 of some 70 graphs, because the number of columns changes from round to round.

Exactness of v23: PASS in all five arms against v22 (script 21b), and eight times each in 22 and 23.

## Test engine v24 (built 25 December, 08:35, not started yet)

`scratchpad/keep/v24`, the whole difference to v22 is `v24/v24.patch`. v22 (which already holds the faster reading) plus five parts and the add-on part, each with its own switch, all off by default. Patch 01 is not in it.

| Switch | Turns on | Chip test 21 | Expected per round |
|---|---|---|---|
| `MUSE_AHEAD=1` | 02, loads ahead | in the engine: 3.67 ms [M] | together with 03: 8.9 ms [M] |
| `MUSE_CHAIN=1` | 03, joined small steps | in the engine: 4.89 ms [M] | see above |
| `MUSE_ROWS=1` | 16 rows per thread for matrices with 6,656 inputs at 8 and 16 columns; 8 rows with the same loads for those that write 6,656, at 16 columns only | same bits; 1.06x and 1.02x; 1.01x and 1.05x [M] | 2 to 3 ms: about 7 at 16 columns, 2 at 8, 0 at 32 [W] |
| `MUSE_JOIN=1` | helper's q, k, v and gate, up in one launch each | same bits as the 16-column routine, but NOT as today's k and v (rounding, see handover.md); 0.478 to 0.309 and 1.938 to 1.830 ms [M] | 1.1 ms [W, 80% of the calculated 1.4] |
| `MUSE_CONV=1` | 04, helper's convolution in one launch | same bits; 96 to 12.6 us [M] | 1.4 ms [W, 80% of 1.7] |
| `MUSE_LORA=1` | joined launches for an add-on (`--lora`) | nothing yet | nothing without an add-on |

**Expected: 13 to 15 ms per round. Mark, written before the run: at least 12 ms and more than 2 standard errors, four starts against five, same answers every time.** The three new parts alone (all against 02 + 03): expected 4.5 to 5.5 ms, mark 3 ms; missed = they stay out.

- Found while building: `MUSE_AHEAD=2` of v23 could not have joined the helper's q, k and v. They are not neighbours in its graph, a norm and a rotation stand between them [reading]. v24 puts the products next to each other.
- Muse's v matrix is Q5_K, so at 8 columns q, k, v and gate stay with today's joined routine; 16 rows only serve gate and up there.

Tests, in this order: `chip-queue/41-speed-v24-first.sh` (same answers as v22?), `41b-speed-v24-engine.sh` (all against off), `41c-speed-v24-new-parts.sh` (all against 02 + 03), `43a-speed-add-on-kernels.sh`, `43-speed-add-on.sh`.

Checked without the chip: compiles and links, both new files give and want the same functions as v22's, v22 unchanged; the layout of the add-on launches replayed in 252 cases (`every number written once`). NOT checked: register spills of the new routines (the build gap was over), and everything that needs the chip.

## An add-on (--lora) in our engine [measured in 34a and 34b, 25 December]

- It works, and the products with the weights stay on our routines. The helper is not touched.
- Today's graph puts the add-on's steps between the products, so the joined launches are off, and so are the joined norm steps behind "output" and "down".
- Cost of today's way, rank 16, half precision, 416 matrices: 6 launches per matrix, about 2,500 more per round; calculated 20 to 35 ms, **measured 45 ms** (12-layer copy, scaled to 52) and 41 ms (whole Muse, script 40).
- `MUSE_LORA=1`: the products with the weights first, then the add-ons of up to 4 matrices in two launches (`muse_lora.hpp`). Calculated 6 to 10 ms, **measured 19 ms** at 16 columns, 18 at 8, 12 at 1, 91 at 128 (today's way: 45, 40, 40, 144); starts differ by about 3 ms. Sums run in another order, so the last bits differ; the mark is therefore "at most twice the difference between half and single precision of today's way".
- Melting it into the file costs 0 ms and should keep it [W], but then it cannot be switched per question.
- **"Right" was MISSED in 34b.** New against today's way differs by 0.111, today's way in half against single precision by 0.109, the add-on's own effect is 0.535. The mark also asked for less than a tenth of the effect (0.053), which today's engine misses against itself: badly chosen by me. That does not turn it into a pass. The kernels alone are right (34a, 1e-6). My explanation: queries, keys and values are rounded to 8 bit, so any tiny change moves the answer by about 0.1. `chip-queue/43b` tests that. **Until it passes, MUSE_LORA is not for daily use.**

### Where the 20 ms go (fit to 34a's table, within 3% at 16 columns, up to 19% for single lines)
| For 52 layers at 16 columns | ms | I had assumed |
|---|---|---|
| reading and writing the results once more to add the add-on | 7.0 | less: memory gives 58 GB/s here |
| starting 416 launches | 6.5 = 16 microseconds each | 5 microseconds each |
| reading A and B | 3.6 | |
| reading the inputs | 2.1 | |
| sum / measured | 19.3 / 19.9 | |
Only real way down: add the add-on's part inside the big product, before the result is stored. Saves the first line and half of the second, 10 ms calculated, 5 cautious. **I would not build it:** melting costs nothing per round. It pays only if add-ons must be switched per question.

## What the first chip tests changed (25 December)

Kernel tests, `chip-queue/results/05-speed-kernels.txt`. "Round" = 16 columns, helper once, Muse once.

| Patch | Measured | Stays for | Expected per round |
|---|---|---|---|
| 01 keep the graph | nothing yet, needs an engine | everything | 3 to 5 ms [G] |
| 02 loads ahead, Q6_K word matrix | 16 columns 1.33x, 8 columns 1.04x, same bits [M] | 8 and 16 columns | 8.5 ms, half in Muse and half in the helper [W from M] |
| 02 loads ahead, Q4_K | 16 columns 0.88 to 0.89x, **mark missed**; 5 to 8 columns 1.03 to 1.27x, same bits [M] | 5 to 8 columns only; at 16 today's routine | 0 |
| 02 helper's Q4_K products in one launch | nothing yet, script 21 | 16 columns if not slower | 0.75 ms [W] |
| 03 joined small steps | norm part saves 19.1 us, **mark of 25 us missed**; silu 22.4, sigmoid 10.5; same bits [M] | 1 to 256 columns, but only if script 23 passes | 3.7 ms in Muse, 0.3 in the helper [W from M] |
| 04 helper's convolution | saves 84 us per call, but 23% of the results differed in the last bits [M]. Cause found and repaired, not yet run, script 21 | 16 and 32 columns if the bits are right | 1.7 ms [W from M] |

Together about 18 to 20 ms of 281, that is 262: **about 7% more words per second**. Only the part that rests on measured routines with the same bits (word matrix and joined steps): 12.5 ms, 4.7%. Number 0 comes on top.

- **Number 0 is probably worth less than the 19 ms below.** The 12-layer copy takes 58.03 ms for 8 columns and 64.10 for 16 [M]; without the word matrix (12.55 and 17.03) that is only 0.13 ms per layer more, 7 ms for 52 layers [W from M]. Its test `twot.exe` never started (sycl8.dll not found); it is part of script 21 now.
- **The table of script 02 does not count.** Its parts add up to 101 ms per pass while the pass took 66 [M]: the first pass, in which the weights are put into their new order, is mixed in. "All other operations 0.682 ms per layer" also contains the attention (0.347). The mark "above 0.5 ms" for numbers 2 and 9 is therefore replaced by the one in the head of `chip-queue/07-speed-profile-two.sh`.
- **Why the server printed no table:** Windows hands the setting "ignore Ctrl-C" down to every program that a background script starts [S, tested here with a stand-in]. The new script switches it back on and has Ctrl-Break, which cannot be ignored, as second way.
- **Why the convolution differed:** the chip joined "times" and "plus" into one step with one rounding less. Recalculated on the processor this changes 23.0% of the results; the chip showed 23.3%. `fp contract(off)` does not reach the operators inside `sycl::vec` [checked offline: `convv.cpp`, `conv.sh`]. Now the products pass through whole numbers, and the machine code no longer holds a joined step in the convolution [checked offline].
- **Reading, 128 columns:** joined launches also take less time there (258 to 168, 474 to 371 and 110 to 78 us) [M]: about 16 ms per 128 words, 2% [W]. Patch 03 now also prepares the int8 numbers for 17 to 256 columns; script 21 tests it.

## Test engine v23 (built 25 December, 03:18; results at the top)

`scratchpad/keep/v23` = v22 with two files new: `ggml-sycl.dll` and `llama.dll`. Sources are v22's plus patches 01 to 03, the whole difference is `v23/v23.patch`. Every patch has its own switch, all off by default:

| Switch | Turns on |
|---|---|
| `MUSE_REUSE=1` | patch 01, keep the graph |
| `MUSE_AHEAD=1` | patch 02 where it gained: word matrix at 8 and 16 columns, helper's matrices at 5 to 8 |
| `MUSE_AHEAD=2` | also the helper's matrices in one launch at 5 to 16 columns; only if script 21 passes it |
| `MUSE_CHAIN=1` | patch 03, joined small steps and the second use of the same int8 numbers |

Not in it: patch 04 (waits for script 21) and the 16-row routine (only if 21 shows at least 5 ms).

Tests, in this order: `chip-queue/21b-speed-engine-first.sh` (same answers as v22?), `22-speed-engine.sh` (what each patch saves), `23-speed-engine-chain.sh` (patch 03 alone, four starts).

**Mark of patch 03:** the first one (at least 25 us saved per norm step) was MISSED with 19.1 us. The new one was set afterwards and accepted by the coordinator: at least 2 ms per pass and more than 2 standard errors, at least 4 alternating runs, off against off first. If this one is missed too, the patch is dead.

## Where a round goes (16 guessed words, 273 to 289 ms, middle 281) [M]

| Part | ms | What we know |
|---|---|---|
| Muse's pass | 200 to 214 | 14.49 GB of weights; at 90 GB/s that is 161 ms. About 46 ms are something else: second look at the activations for 16 columns (the waiting 16-row routine), about 1,350 separate launches (26 per layer), attention |
| Helper | 61 to 62 | see below |
| Start | 9 to 10 | building and placing Muse's graph again in every round: "graphs reused = 0" in every log since the helper shares the memory [M] |
| Rest | 3 to 4 | 12.9 MB of scores copied to the processor, choosing words there |
| Feeding | 0.0 | already hidden behind other waiting |

The helper's 61.5 ms:

| Part | MB | ms |
|---|---|---|
| Word matrix, Q6_K, 68.7 GB/s [M] | 1103 | 16.0 [W] |
| Five layers, Q4_K, 74.4 GB/s [M] | 1313 | 17.6 [W] |
| Feeding matrix, keys and values of the new words | 163 | 2.3 [W] |
| Ten convolution matrices, BF16 | 221 | about 3.4 [G] |
| **Not explained by reading weights** | | **about 22** |

The 22 ms are the largest unknown in the whole round. `chip-queue/02-speed-profile.sh` splits them up; suspects are about 345 launches (57 per layer, 24 of them in the four convolutions, plus the feeding graph and the pair scores) [W], two graphs built per round, and waiting between the two. Choosing the 16 best of 202,048 words is small: below 1 ms [W].

## Ranked list

"Exact" = same bits as today. Gains are per round of 281 ms and do not all add up perfectly.

| # | What | Gain | Exact | Risk | State |
|---|---|---|---|---|---|
| 0 | 16 rows per thread for Muse (`kern/muse_two.hpp`, coordinator) | about 19 ms [W] | yes | low | was waiting before me |
| 1 | **Loads asked for ahead in Q6_K and Q4_K**, helper's q/k/v and gate/up in one launch each | about 9 ms [W]: word matrix 3 ms in Muse and 3 in the helper, Q4_K 2.5, joined launches 0.75 | yes, tested by script 05 | low | patch 02, test program compiled, no register spills [checked offline] |
| 2 | **Small steps between two matrices in one launch**: norm + add + norm + rounding to int8; sigmoid or silu times + rounding | 312 launches fewer per pass, 3 to 9 ms [G] | tested by script 05; can differ in the last bit of a scale, then it needs a quality test | middle: stale data if the note on the scratch memory is wrong | patch 03 |
| 3 | **Keep Muse's graph between rounds** | 3 to 5 ms [G] | yes | low, but a path that hardly ever ran beside the helper | patch 01, read by the critic |
| 4 | Helper's convolution in one launch instead of six | 100 launches fewer, 1 to 3.5 ms [G] | tested by script 05 | low | patch 04 |
| 5 | New values for MUSE_COST after number 0 | +2% words per second [M on 1,175 recorded rounds, with worked-out times] | yes | none | needs the measured times of number 0 |
| 6 | Helper looks at the two high bits of the word matrix first, then scores 512 words exactly | 16 to 7 ms; after number 1 it is 13 to 7, so 6 ms [W] | Muse's text yes, the guesses no | middle | idea with a first check, see below |
| 7 | Convolution matrices of the helper from BF16 to Q6_K | 130 MB less, 1.5 to 2 ms [W] | Muse's text yes, the guesses no | low | recipe below |
| 8 | Choose the best words on the chip instead of copying 12.9 MB | 2 to 3 ms [G] | yes for temperature 0 | middle: every sampler setting needs a way | idea |
| 9 | Second step of number 2: q norm + rotation, k norm + rotation + store | 3 launches per layer, 1.5 to 4 ms [G] | testable | middle | only if the profile says that launches are dear |

State of 24 December, before the chip tests (see the table above for today's numbers). Numbers 0 to 4 together: **3 to 17% more words per second**, and nothing of it is shown yet.

- If every part does what I expect: 281 to about 241 ms, 17% more words per second. Of these 40 ms, 28 are worked out from measured speeds (19 of them number 0, which is not my work) and 12 are guesses about launches and graph building.
- If every part just meets its pass mark: 27.5 ms, 281 to 253, 11% [the critic's sum].
- The same without number 0: about 8.5 ms, 3%.
- Script 05 gives the real speed of number 1; its number then replaces the 9 ms here (I expect 85 GB/s, the pass mark is only 76).

Numbers 5 to 9 could add up to 15 ms, all of it unproven.

**16 guesses stay right.** Replay of 1,175 recorded rounds, 9 sets of sizes times 3 cost cases (27 combinations looked at, so differences below 1% mean nothing):

| Cost of a round | 15 fixed | best choice among 7/15/31 |
|---|---|---|
| today | 16.32 words/s | 16.47 |
| with number 0 | 17.50 | 17.85 |
| with everything | 20.40 | 20.77 |

## Reading (passes of 128 words)

- The weights are read once per pass, so 161 ms per 128 words is a floor: about 800 words per second [W]. The arithmetic for 128 columns takes about 45 ms at full speed and hides behind the loads [W].
- The wide routine works in groups of 256 columns; the limit of 128 in `muse-setup.h` leaves half of each group empty. With 256 the floor is about 1,600 words per second [W]. **After the wide routine has passed its test, 256 is worth one run with `MUSE_UBATCH=256`, but only after asking the user:** the screen froze once when graphics memory was full. The limit is there because more columns need more graphics memory (comment in `muse-setup.h`); 128 more columns cost about 40 to 60 MB [W: gate and up of the feed-forward are 20 MB, the rest smaller], so look at the free memory first.
- Number 2 now helps here too, with its int8 part (see above). Number 1 does not touch 128 columns.

## Pass marks and tests

Written before any run.

1. `chip-queue/02-speed-profile.sh` (7 min): "all other operations" above 0.5 ms per layer at 16 columns: number 2 comes first and number 9 is worth building. Below 0.25 ms: drop numbers 2 and 9.
2. `chip-queue/05-speed-kernels.sh` (2 min): "all good" three times. Number 1 goes in if Q6_K at 16 columns is at least 1.10x and Q4_K at 16 columns is not slower. Number 2 goes in if "norm, add, norm, int8" saves at least 25 microseconds per call at 16 columns. Number 4 goes in if the convolution saves at least 50 microseconds per call.
3. In the engine, one patch at a time in the order 01, 02, 03, 04 (each fits on the one before; `patch -p1` in the source folder). If number 0 is built in first, the places in `muse_xmx.hpp` where 02 chooses the routine (`launch`, `batch`) may need merging by hand. For each of them:
   - **Same bits:** temperature 0, same text AND same log chances over 500 words, with the patch on and off. First off against off: only if two runs without the patch agree to the last digit can a difference be blamed on the patch (the critic found readings of the same text that differ, board 03:07). The text alone can hide a small error. For 01 with 1 and with 8 branches, `LLAMA_GRAPH_REUSE_DISABLE=1` against `0` (the critic's test). For 03 and 04 `MUSE_CHAIN=0` against `1`; for 04 also the guesses byte for byte (MUSE_LATTICE).
   - **Faster:** one run each cannot decide, as Muse's pass alone varies between 200 and 214 ms. So after a warm-up off, on, on, off, at least 4 runs of each kind on the same text. Pass if the difference of the means is above 2 standard errors AND in the right place: 01 in the start value, 02 and 04 in the helper's value, 03 in Muse's pass. Use these single values of MUSE_TIME, not the whole round.
4. At the end all patches together against today's engine in the same way. Small gains do not simply add up.

## Number 6, a first check

In the layout on the chip the two high bits of every Q6_K weight lie apart from the four low bits. High bits and scales are 82 of 210 bytes: 431 MB instead of 1,103. `analysis/top2bits.py` compared both on 20,480 of the 202,048 rows [M on the processor]:

- error of a weight 0.33 of its size; error of a score about a third of the spread of all scores
- then over ALL 202,048 words with 48 made-up states (`analysis/top2full.py`): 16 random ones, 16 near one word, 16 between four words. Share of the true 16 best words that is found [M on the processor]:

| Words kept | random | near one word | between four words |
|---|---|---|---|
| 128 | 90.2% | 98.8% | 98.8% |
| 256 | 96.5% | 99.6% | 99.2% |
| 512 | 99.2% | 100% | 100% |

The best word was found in every case from 128 words on.

Weak point: these are made-up states, not the helper's real ones. Quality test before building anything on the chip: write out about 200 real states of the helper once, count how often the 16 best words are complete, and replay the rounds. Pass mark: at most 1% fewer accepted words.

## Number 7, recipe

The mode COPY ignores the wish for single tensors (llama-quant.cpp, line 289). So: `llama-quantize --allow-requantize --tensor-type-file FILE helper.gguf copy.gguf Q4_K_S`, where FILE names every kind of tensor: `conv_proj=q6_k`, `selector=bf16`, `attn_=q4_k`, `ffn_=q4_k`, `fc=q4_k` (first match wins, so conv_proj stands first). Tensors that already have the wished type are copied. Check afterwards that only the ten changed. Then `MUSE_LATTICE` on both files over the same texts. Pass mark: accepted words per round at most 0.5% lower and the helper at least 1.2 ms faster. The original stays.

## Dead, with the reason

- **Skip the helper and use its leftover guesses**: 9 thresholds, all lose 1.4 to 16% words per second [M on recordings]. The leftovers are too sure of themselves.
- **Score only frequent words plus the words of the chat**: 10 to 12% fewer accepted words for 4% less time (7 list sizes, with and without the prompt's words) [M on recordings]. Number 6 replaces it.
- **Helper during Muse's pass**: it needs Muse's inner states up to layer 50 of 52, and the chip is limited by memory, so both would only share the same bandwidth [W].

## Files

- `patches/01-reuse-graphs.patch` to `04-helper-convolution.patch`
- `kern/muse_ahead.hpp`, `kern/aheadt.cpp`: number 1 and its test. `kern/muse_chain.hpp`, `kern/chaint.cpp`: numbers 2 and 4 and their test. `kern/patcht.cpp`: the helper's products in one launch and the second use of the same int8 numbers, on the patched header. `kern/w.bat` compiles, `kern/chk.sh` looks for register spills offline.
- `kern/convt.cpp`: test of the repaired convolution. `kern/convv.cpp`, `kern/conv.sh`: which arithmetic a routine really uses, offline. `tests/prof_two.py`: the repaired profile
- `analysis/`: replays (`skip.py`, `short.py`, `count.py`), `top2bits.py` and `top2full.py`

## Sources

- What a launch costs and why many small kernels hurt: [Kernel Launch](https://www.intel.com/content/www/us/en/docs/oneapi/optimization-guide-gpu/2023-1/kernel-launch.html), [Immediate Command Lists](https://www.intel.com/content/www/us/en/docs/oneapi/optimization-guide-gpu/2025-0/immediate-command-lists.html), [Executing Multiple Kernels at the Same Time](https://www.intel.com/content/www/us/en/docs/oneapi/optimization-guide-gpu/2023-2/executing-multiple-kernels-on-the-device-at-the.html)
- Threads and cores: [Thread Mapping and GPU Occupancy](https://www.intel.com/content/www/us/en/docs/oneapi/optimization-guide-gpu/2025-2/thread-mapping-and-gpu-occupancy.html)
- Neighbouring work items share a thread (used by the joined launches): [Sub-Groups and SIMD Vectorization](https://www.intel.com/content/www/us/en/docs/oneapi/optimization-guide-gpu/2024-1/sub-group.html)
- Loads and gathers in ESIMD: [ESIMD functions](https://github.com/intel/llvm/blob/sycl/sycl/doc/extensions/supported/sycl_ext_intel_esimd/sycl_ext_intel_esimd_functions.md)
- Joined "times" and "plus": [-ffp-contract](https://www.intel.com/content/www/us/en/docs/dpcpp-cpp-compiler/developer-guide-reference/2025-2/ffp-contract.html) (default "fast", also across statements), [Clang Language Extensions](https://clang.llvm.org/docs/LanguageExtensions.html) (the pragma, and that "fast" may override it)
- Ctrl-C handed down to child programs, Ctrl-Break always delivered: [SetConsoleCtrlHandler](https://learn.microsoft.com/windows/console/setconsolectrlhandler), [CTRL+C and CTRL+BREAK Signals](https://learn.microsoft.com/windows/console/ctrl-c-and-ctrl-break-signals)
