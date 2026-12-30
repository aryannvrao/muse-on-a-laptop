# Speed: handover, 25 December, 14:10

[M] measured, [W] worked out, [G] guess.

## Why v24's helper guesses differ: MUSE_JOIN, rounding, harmless
- The helper's k and v matrices (Q4_K, 1,024 rows each) are at today's limit `split_rows()` = 1,024 (`muse_xmx.hpp`): without MUSE_JOIN every column goes through the one-column routine, with MUSE_JOIN all 8 or 16 columns go through the wide one.
- Both routines have the same source line (plus product, minus product). The compiler ordered them differently [M, read from the compiled routines in v24's own cache folder]: one column = `(S + 8 plus products) - (sum of 8 minus products)`, 2 to 32 columns and the joined launch = plus, minus, plus, minus. Intel's compiler may do that by default (fp-model fast: the compiler decides the order).
- Replayed on the processor with the helper's real k and v and random activations [M]: 93% of the numbers differ in the last bits, typically by 3e-7 of their size. Both are equally far from the exact sum (2.4e-7 and 2.6e-7). So neither is wrong, and no source was changed.
- Not a stale or wrongly joined row [read]: the remembered int8 groups are keyed by tensor, address, graph and width, and a joined product may only pass nodes that read the same input. The guesses were also the same in all 8 starts with all switches [M], and about as many were taken.
- The other parts keep the bits: 16 rows, loads ahead, convolution, and the plus and norm steps that are grouped differently behind the convolution (order of all float steps compared, [M] in the compiled routines). Muse has no Q4_K matrix, so MUSE_JOIN cannot touch Muse's own numbers.
- Chip test 21 said "same bits" for q, k, v because it compared with the 16-column routine, not with the one-column routine the engine really uses.
- Still open: seen in the routines, not yet in the engine. Mark 1 of script 44 decides (MUSE_JOIN alone against the four others).

## What I recommend for daily use
MUSE_AHEAD, MUSE_CHAIN, MUSE_ROWS, MUSE_CONV = 1. MUSE_JOIN stays out for now: it brings about 2 ms per round [W: helper 4 ms faster with JOIN and CONV together, CONV about 1.7], but with other guesses Muse gets other column counts, and then long answers can part where Muse is torn between two words. Without it every difference from the daily engine is a fault, which makes the test sharp.

## Next: chip-queue/44-speed-v24-against-daily.sh
At most 14 minutes per start, about 33 minutes in 3 starts [W]. Marks in its head. Program `speed/tests/daily_try.py`, dry test `test_daily.py` (all good, 41 sudden stops). Summary without the chip: `python speed/tests/daily_try.py report` (from the team folder).
Not tested, needs the chip: real speeds and minutes, Windows' memory counter for this program, whether the re-reading of one word at a split is quick (only arm `all`).

## Traps
- v17r is byte for byte the engine of the daily app [M, three files compared] and ALREADY has the faster reading (v22's ggml-sycl.dll). Do not expect faster reading from v24.
- `FAULT ... guesses DIFFERENT` in engine_try.py is expected for `join` and `all`, a real fault for every other arm.
- Same guesses are needed for a word-for-word comparison: Muse's own v matrix (Q5_K) also rounds differently at 1 column and above 8 columns, in the daily engine too.
- The queue's printout shows only the last lines; everything is in chip-queue/results/ and scratchpad/today/*.jsonl.
- Names of compiled routines begin with a dot (`ls -A`). Tools: speed/analysis/order/ (3 steps, no chip).
- To put v24 into the app, engine.py must set the four switches; they are off by default. v24 differs from v17r in four files: ggml-sycl.dll, llama.dll, llama-common.dll, llama-server-impl.dll.
