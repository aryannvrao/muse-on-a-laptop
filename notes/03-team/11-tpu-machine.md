# Muse add-on training on a TPU: the machine side (speed, 25 December)
[M] measured, [S] source (list at the end), [W] worked out, [G] guess. **Nothing here has run on a TPU.**

## Answer
- **Kaggle's free TPU is a v5e-8** (8 chips, 15.75 GiB usable each) [S1, S2]. Muse's text part fits in **half precision**, with up to about 32,000 positions per step (8 x 4k, 4 x 8k, 2 x 16k). 8-bit weights are needed only for more.
- **Speed: 3,400 positions per second calculated, 1,700 cautious.** Against 60 on the two T4 (training's working figure, I found no measurement) that is about 28 times, cautious, if little is padding. With every example padded to 4,096 only about 10 times remain.
- **The narrow place while loading is ordinary memory:** one author reports about 32 GB [S3], nobody official says a number. Write block by block onto the chips.
- **Colab:** the free chip (v5e-1, 16 GB) is only for tests of our code. The paid one (v6e-1, 32 GB) could train Muse with 4-bit weights, which is extra work.
- **Largest risk:** waiting for a TPU. One project waited 31 and 40 hours [S5].

## 0. How many weights
29.6 billion is the published count WITH the picture part [S9]. The text part has **27.85 billion** [W]: 52 blocks x 483.9 million + two tables of 202,048 x 6,656. At 8.5 bits each that is 29.59 GB, exactly the published 8-bit text file. Half precision (bf16): **55.7 GB**.

## 1. Memory per chip
Plan with at most **15 GB** on v5e (16.9 GB usable) and **30 GB** on v6e (31.25 GiB = 33.5 GB usable) [S6, S7].
| Part, weights split over all 8 chips [W] | GB per chip |
|---|---|
| weights, half precision | 6.96 |
| weights, blocks in 8 bit, the two tables in half precision | 3.9 |
| add-on + gradient + Adam, single precision | rank 16: 0.21, rank 32: 0.42 |
| kept between blocks (only each block's input) | 0.69 per 1,000 positions on the chip |
| inside the one block being computed | 0.23 per 1,000 positions on the chip |
| one block fetched from the others, room for two | 1.94 |
| scores of 512 positions x 8 texts, with gradient | 1.0, but not at the same time as the two lines above; the table counts 0.2 |
| program, buffers, gaps | 1.0 [G] |

Sum in GB per chip, rank 16 (rank 32: +0.2). "Texts" = texts in one step over all 8 chips. **Bold = does not fit v5e.**
| Positions per text | Texts | half, split | half, fetched | 8 bit, split | 8 bit, fetched |
|---|---|---|---|---|---|
| 4,096 | 1 | 8.9 | 10.8 | 5.7 | 7.6 |
| 4,096 | 8 | 12.2 | 14.1 | 9.0 | 11.0 |
| 8,192 | 4 | 12.2 | 14.1 | 9.0 | 11.0 |
| 8,192 | 8 | **16.0** | **17.9** | 12.8 | 14.8 |
| 16,384 | 2 | 12.2 | 14.1 | 9.0 | 11.0 |
| 16,384 | 4 | **16.0** | **17.9** | 12.8 | 14.8 |
| 16,384 | 8 | **23.5** | **25.5** | **20.4** | **22.3** |

- With "fetched" and one text per chip, v5e ends at 4,096 (half) or 8,192 (8 bit). Fewer texts than chips means that chips must share a text (split by position or by matrix); today's code cannot do that.
- v6e-8: the whole table fits in half precision.
- More texts per update: add up gradients over several steps, no extra memory worth naming.
- **Two things would break the table:** the attention table written out in full (32 x L x L: 1.1 GB at 4k, 17 GB at 16k) and scores for all positions at once (3.3 GB at 4k). Training's program already does both in slices.

### If half precision is too tight: 8-bit frozen weights
Per output row and **group of 64** inputs: scale = largest value / 127, numbers as int8, scale in half precision. 64 because a chip's share of 6,656 is 832 = 13 x 64; groups of 128 would be cut in the middle. Rounding error 0.6% (normal numbers) to 0.8% (heavier tails) [M, random numbers, not Muse's weights].
Fetch the int8 numbers, turn them into bf16 only on the chip and one matrix at a time. This also **halves the sending**. No gradient is needed for frozen weights, so nothing else changes. Qwix has a ready way too, but its add-on page shows only 4 bit (nf4) [S8].

## 2. Splitting and speed
**Work** [W]: 156 billion operations per position (forward, forward again, backward to the input; none for frozen weights). Attention adds 7% at 4k and 27% at 16k if all blocks look at everything; with the real limit of 2,048 for 39 of the 52 blocks about 10% at 16k.
**Yardstick** [S4]: add-on of rank 64 on a 31B model, 4,096 positions, 8 texts per step, 4 chips of kind v5p: 1.21 s per text. They write 763 tokens per second; 4,096 / 1.21 s = **3,385 positions per second**, so about three quarters was padding [W]. That is one third of the chips' peak.

| 8 chips | v5e-8 | v6e-8 |
|---|---|---|
| peak, bf16 [S6, S7] | 1,576 trillion/s | 7,344 trillion/s |
| one third of peak, as in the yardstick | 3,400 positions/s | 16,000 |
| **cautious** (half; v6e less, its memory is only 2x faster at 4.7x the arithmetic) | **1,700** | **6,000** |
| 20 hours, cautious | 120 million positions | 430 million |

| Way to split | A: split matrices, all chips on the same texts | B: every chip its own texts, a block's weights are fetched |
|---|---|---|
| sent per chip and block | 0.57 GB at 4k positions per step, 4.6 GB at 32k | 1.69 GB always (8 bit: half) |
| sending per step on v5e, 50 to 100 GB/s assumed | 0.3 to 0.6 s at 4k; 2.4 to 4.8 s at 32k | 0.9 to 1.8 s |
| computing per step at half of peak | 0.8 s at 4k; 6.5 s at 32k | the same |

**Recommendation: B with 8 texts, as training has written it.** B wins above about 12,000 positions per step. One axis "chips" is enough. For 8k and 16k later: two axes, texts x matrices (4 x 2, 2 x 4); there the 2 key/value heads must lie whole on every chip, since 2 heads cannot be split over 4 or 8 [S3 and S4 met the same].

**Padding decides more than anything else here.** The dry run's round has 238 texts and 356,000 words: padded to 4,096 that is 975,000 positions, only 37% filled.
| One round | Time |
|---|---|
| two T4, training's estimate | 1.5 to 1.6 h |
| v5e-8, cautious, all padded to 4,096 | about 10 minutes |
| v5e-8, cautious, sorted into lengths 1,024 / 2,048 / 3,072 / 4,096 | about 4 to 5 minutes [G for the filled share] |
Sort by length and keep the positions per step equal (32 x 1,024, 16 x 2,048, 8 x 4,096): same memory, but each length is compiled once.

**These speeds are for training on finished answers.** Reward from tests (GRPO, the new candidate) must first let Muse WRITE answers, and that is usually the larger part of the time. Our program cannot write yet. One author ran GRPO with an add-on on this TPU with Tunix, mostly on Gemma 3 12B and 27B, below 10 s per step [S14]; length of the answers not given.

## 3. The weights in every session
| | |
|---|---|
| ordinary memory | about 32.2 GB [S3, one author]. Google's own 8-chip machine has 384 GB; the often quoted 330 GB belonged to the old v3-8. **Print /sys/fs/cgroup/memory.max first** |
| disk | kept: 20 GB in /kaggle/working [S2]. S3 stores 54 GB outside of it, so there is more, size unknown. Not needed if read by byte range |
| time | onto the chips 14 to 22 s for 52 to 54 GB [S3, S10], without the download. Download 5 to 20 minutes [G] |
| requests | 55.7 GB in pieces of 64 MB = about 900; allowed are 3,000 per 5 minutes without an account [S11] |

- **Repaired by training at 12:59:** `load()` first stacked 52 blocks of a kind in ordinary memory, 27.6 GB for up, gate or down [W]. Now one block at a time goes into an empty stack on the chips, about 1 GB [read, not run].
- **Trap:** in S3 chip 0 rose to 15.3 GB while loading, the others to 8.6. Cut in ordinary memory and send each chip its own part (`make_array_from_callback`, as training does).
- Two authors saw or avoided hanging downloads with Hugging Face's Xet; plain HTTP works [S10]. Training's reader is plain HTTP.

## 4. Pitfalls
1. **Compiling:** first step 3 to 8 minutes in S4; S3 needed 15 minutes for 4,096 positions. One loop over the blocks (`scan`), as training has it, should be shorter [G]. Every new shape compiles again, so few fixed lengths, and the last batch filled up with weight 0.
2. **Keep the compiled program:** `jax_compilation_cache_dir` in /kaggle/working, attach it next time. Another jaxlib version, other flags or another number of chips make it useless [S12].
3. **`jax.checkpoint` inside `scan`:** set `prevent_cse=False`; the protection is unnecessary there and can cost speed [S13].
4. **jax:** 0.10.2 to 0.11.1 are reported on this machine. Use what is installed; do not update jax, jaxlib or libtpu [S3].
5. **Saving:** add-on 0.42 GB, with Adam 1.26 GB (rank 16). Every 15 minutes, keep the last two, and stop by itself after 8.3 of the 9 hours.
6. **End of the run:** libtpu may crash after a successful run, then Kaggle marks it as failed and it cannot be attached as an input [S3]. So write everything out before the end; if it happens, download the files by hand.
7. **After a crash** the chips stay busy for 10 to 30 s; wait and try again [S2, S10].
8. **Waiting:** 31 and 40 hours in one project [S5], 50 to 60 people in line at the end of a competition [S14]. A slip at the start costs a day, so test everything on fake chips first: `XLA_FLAGS=--xla_force_host_platform_device_count=8` on an ordinary Kaggle processor notebook, with 2 blocks and small widths.
9. **Memory before loading:** let the compiler plan the step from mere shapes and print its number (training's step A does it). Above 15 GB: 8 texts of 3,072, or 8-bit weights.

## 5. Colab
| | v5e-1 | v6e-1 |
|---|---|---|
| who | also free | paid only [S15] |
| chips, graphics memory | 1, 16 GB | 1, 32 GB |
| ordinary memory, printed by users | 47 GiB | 172 GiB [S16] |
| price, measured by a user in July | 2.92 units per hour, about 0.29 dollars | 4.08 units, about 0.41 dollars [S17] |
| longest session | free: at most 12 h, no promise; paid: 12 h, Pro+ up to 24 h [S18] | the same |
| Muse, half or 8 bit | no (55.7 / 28.8 GB) | no (8 bit leaves no room for the training itself) |
| Muse, 4 bit | no | **yes** [W]: 25.5 GB at 4k, 29.3 GB at 8k, 16k not |
| speed with 4 bit | | 2,000 positions/s calculated, 750 cautious |

- **Use of the free chip:** compare our code with the original on 2 to 4 real blocks (4 blocks + tables = 9.3 GB in half precision), compile times, real speed of one chip. It cannot test the splitting. Do this BEFORE waiting for Kaggle.
- **The paid chip** is a fallback if Kaggle's queue is too long: about 0.15 dollars per million positions, cautious. The rounding is as coarse as in today's T4 notebook (4 bit), Kaggle's half precision is cleaner. Whether the user's plan contains units, only the user can see.

## 6. What the first session should print
kind and number of chips, memory.max, free disk, jax version; seconds for the download; planned and real peak per chip; compile seconds; seconds per step from the third step on.
**Marks, written now:** at least 1,700 positions per second = as planned; 600 to 1,700 = still worth it; below 600 (10 times the T4 figure) = search for the fault before training.

## Sources
S1 [Kaggle: New TPU v5e-8s, phasing out v3-8s](https://www.kaggle.com/product-announcements/607202) (title only, the page does not open for me) · S2 [setup guide, checked 28 Nov 2026](https://gabrubuilds.com/guides/kaggle-free-tpu/) · S3 [27B model in JAX on Kaggle's v5e-8](https://huggingface.co/ChukarAI/Qwen3.8-27B-JAX-TPU) · S4 [LoRA on 31B, TPU against H100](https://arxiv.org/html/2605.25645) · S5 [data-synth-tpu](https://github.com/AhmadSaeedZaidi/data-synth-tpu) · S6 [v5e](https://docs.cloud.google.com/tpu/docs/v5e) · S7 [v6e](https://docs.cloud.google.com/tpu/docs/v6e) · S8 [Qwix LoRA](https://qwix.readthedocs.io/en/latest/lora.html) · S9 [architecture gallery](https://sebastianraschka.com/llm-architecture-gallery/models/muse-glimmer-30b.md) · S10 [kaggle-tpu-inference](https://github.com/YLiu95/kaggle-tpu-inference) · S11 [Hugging Face limits](https://huggingface.co/docs/hub/en/rate-limits) · S12 [compile cache](https://docs.jax.dev/en/latest/persistent_compilation_cache.html) · S13 [jax.checkpoint](https://docs.jax.dev/en/latest/_autosummary/jax.checkpoint.html) · S14 [two weeks](https://chloechiaw.github.io/two-weeks) · S15 [Colab chips](https://fastero.com/blog/google-colab-gpu) · S16 [Colab memory](https://fastero.com/blog/colab-ram) · S17 [Colab units](https://fastero.com/blog/colab-compute-units) · S18 [Colab FAQ](https://research.google.com/colaboratory/faq.html)
All pages were read through a page reader; S15 to S17 are a private blog with users' measurements.
