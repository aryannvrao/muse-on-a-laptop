# Muse engine for the Arc 140T

A version of llama.cpp (b13614, SYCL) with its own routines for this chip. It only does something special for a model file
called `*Muse-Glimmer*`.

## What is different

| Part | What it does | File |
|---|---|---|
| Matrix products | Unpack 4-bit weights with plain arithmetic and multiply on the XMX units. The next weights and activations are requested while the current ones are worked on, so memory and arithmetic overlap. | `muse_xmx.hpp` |
| Batches | Products of the same input (q, k, v, gate; both feed-forward inputs) run in one launch. | `ggml_sycl_muse_collect` in `ggml-sycl.cpp` |
| Attention | Reads the 8-bit chat memory directly instead of unpacking it first. | `muse_attn.hpp` |
| Start-up | Sets what this chip needs, clears old file cache so that weights land in fast memory, reads the model directly from disk. | `muse-setup.h` |
| Layer loops | `MUSE_LAYERS="0-10,8-51"` plays layers 8-10 twice, any order works. `MUSE_LOOP="24-27*2@0.5"` is the damped form. | `muse-glimmer.cpp` |
| Switch | LM Studio starts `muse-switch.exe`. Muse goes to this engine, every other model to LM Studio's own unchanged one. | `muse-switch.c` |

Off switches, as environment variables: `MUSE_SETUP=0`, `MUSE_SWEEP=0` (memory clearing), `MUSE_BATCH=0`, `MUSE_ATTN=0`,
`MUSE_XMX_COLS=0`.

## Engine v2 (used by the Muse app, not by LM Studio)

| Part | What it does | Switch |
|---|---|---|
| Tree of guesses | The helper guesses several possible continuations; Muse checks all of them in one round and follows the right branch. One lane only. | `MUSE_TREE=8` |
| Copy rule | When Muse repeats something from the conversation, up to 63 words are copied and checked at once. | `--spec-type ngram-mod,draft-dflash2` |
| Shared start | A second lane takes over the start of another lane's conversation without reading it again. | `MUSE_SHARE=1` |
| Cutting | Text can be taken out of the middle of a conversation; the rest is not read again. Possible because the 13 layers that see far use no positions. | `--cache-reuse 24` |
| Unsure words | The answer's `timings` list the words Muse gave a small share to. | `MUSE_UNSURE=0.45` |
| Loops by doubt (experiment) | Layers run twice, only in rounds where the helper is unsure. | `MUSE_DEEP`, `MUSE_DEEP_BELOW` |

One text, tokens/s, before (chain of 7 guesses) and with v2: code 11.1 -> 14.9, editing 22.1 -> 28.7, explanation 8.0 -> 10.3, web page 16.5 -> 19.2.
Many texts together: about 35 tokens/s with 8 lanes.

## Rebuild

1. Unpack llama.cpp b13614 and apply `source/muse.patch` in it (`patch -p2 < muse.patch`).
2. Configure with the Intel oneAPI compiler: `cmake -B build -G Ninja -DGGML_SYCL=ON -DGGML_SYCL_F16=ON -DCMAKE_C_COMPILER=cl -DCMAKE_CXX_COMPILER=icx -DCMAKE_BUILD_TYPE=Release`.
3. Build `llama-server`. The first start compiles the routines for the chip and takes a minute or two longer.

`tests/test_xmx.cpp` checks every format against a plain reference calculation and prints the speed.

## Results (23 Dec 2026, words = tokens)

Same 8 prompts, one run per setup, on mains power. "Repeated" = copying code or data back.

| Setup | New text | Repeated | Reading |
|---|---|---|---|
| LM Studio 2.89.0, helper 6, 16k context | 6.28/s | 11.84/s | 114/s |
| This engine, helper 7, 16k | 12.69/s | 28.73/s | 113/s |
| This engine, helper 7, 96k, `--no-host` | 13.36/s | 29.96/s | 112/s |
| This engine, helper 10, 16k | 12.03/s | 31.00/s | 113/s |
| This engine, helper 15, 16k | 11.15/s | 37.18/s | 113/s |

Long chat at 96k: read 24,687 words at 95/s, then wrote 7.9/s. Without `--no-host` the engine stops at 64k and 96k (graphics memory).

Accuracy against the original routines on 2,048 words of ordinary text: same top word 99.9%, KLD 0.0009.

## Layer loops

Average score on made-up maths, ordering, code, date and letter questions; 300 questions not used for choosing.

| Layers played twice | Score | All right | Same top word on ordinary text | Text surprise |
|---|---|---|---|---|
| none | 0.345 | 62/300 | 99.9% | +0.3% |
| 3-8, 18, 20 | +0.042 ±0.012 | 85/300 | 88.4% | +21% |
| 3-8, 17, 18, 20 | +0.040 ±0.011 | 84/300 | not measured | not measured |
| 3-8, 9-10, 17, 20 | +0.030 ±0.009 | 76/300 | not measured | not measured |
| 3-8, 9, 17, 18 | +0.023 ±0.009 | 77/300 | not measured | not measured |
| 3-8 | +0.009 ±0.005 | 67/300 | 94.8% | +0.5% |
| 3-8, 17 | +0.006 ±0.006 | 70/300 | 94.6% | +1.7% |
| all 52 | -0.225 (24 questions) | 3/24 | not measured | not measured |

Leaving layers out: 25 alone +6.8% surprise, 2+25 +23%, 2+22+25+35 +54%. Not worth it.

## Use in LM Studio

Installed and selected on 23 Dec 2026.

Back to LM Studio's engine: `lms runtime select llama.cpp-win-x86_64-vulkan-avx2@2.89.0`, then load the model again.
Back to this one: `lms runtime select llama.cpp-win-x86_64-vulkan-avx2-muse@1.0.0`. An LM Studio update may select its own engine again.
Install elsewhere: copy `package/llama.cpp-win-x86_64-vulkan-avx2-muse-1.0.0` to `~/.lmstudio/extensions/backends/`, then select it.

Measured inside LM Studio, same prompt on both, one run each:

| Prompt | LM Studio 2.89.0 | This engine |
|---|---|---|
| TCP or UDP, short answer | 7.67/s | 15.56/s |
| Give a code file back with one line added | 12.08/s | 25.78/s |
| How a fridge works, 1,077 words | not measured | 10.55/s |

What the switch does for Muse: adds the 96k settings, leaves out options only LM Studio's engines know (`--no-direct-io` and similar), and
keeps compiled chip routines in `muse/cache`. Without that cache the first load takes about 2 minutes, for example after a graphics driver update.

Fixed during the install: the first package lacked Intel's `libsycl-*.spv` files, which are needed only when routines are compiled, so it
crashed on any start with an empty cache.
