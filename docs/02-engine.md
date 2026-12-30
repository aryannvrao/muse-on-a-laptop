# The engine: why it was slow, and what changed

Source: [`engine/`](../engine). Original notes: [plan](../notes/03-team/06-engine-plan.md), [driver](../notes/03-team/07-engine-driver.md), [handover](../notes/03-team/08-engine-handover.md), [critic's review](../notes/03-team/05-critic-engine-review.md).

## The reasoning

To write one token, the chip reads all the weights once: 14.5 GB. The memory of this laptop delivers about 60 to 80 GB a second, so four to six such readings. So a plain model can't write much faster than memory speed divided by file size, whatever the chip can compute. There are exactly three ways out:

1. **Waste nothing around the reading.** Compute while the next weights are already on their way.
2. **Get several tokens out of one reading.** A small helper guesses, the big model checks all guesses in one round.
3. **Read less.** A smaller file, or fewer layers.

Way 3 was tried and dropped. A 3-bit file saved only 3% of the time per round, because its weights are more work to unpack. Leaving out layers hurt at once.

The processor and the NPU don't help with writing, because they share the same memory.

## What was built

| Part | Idea | Result |
|---|---|---|
| Own matrix routines (`muse_xmx.hpp`) | unpack 4-bit weights with plain arithmetic, multiply on the chip's matrix units, request the next weights meanwhile | about twice the speed for new text |
| Joined launches | products with the same input run together | part of the above |
| Own attention (`muse_attn.hpp`) | read the 8-bit chat memory directly | long chats: 56 to 112 tokens/s read at 57,000 tokens |
| Tree of guesses | the helper guesses several branches, the model follows the right one | code 11.1 to 14.9 tokens/s, editing 22.1 to 28.7, explanations 8.0 to 10.3 |
| Copy rule | text repeated from the chat is copied and checked in blocks of up to 63 tokens | 28 to 37 tokens/s when giving code back |
| Shared start | a second conversation takes over the start of another one | saves reading the same start twice |
| Cutting | old text is taken out of the middle of a chat without reading the rest again | 28 of 29 answers unchanged afterwards |
| Spelling memory | names that already stand in the chat help at unsure letters | 73 instead of 22 of 88 weak spots right |
| Longest chat that fits | the program chooses the chat length from the free memory | up to 262,144 tokens; 5 of 5 hidden facts found in a test up to 35,000 |

**Why cutting works here.** 39 of the 52 layers see only the last 2,048 tokens. The other 13 see everything and use no positions. So text can disappear from the middle, and the far layers don't notice a gap. Joining texts that were read separately fails, though: each one still "knows" that it was the first.

## Planned against measured

The plan promised 15.5 to 17.5 ms less per round for the later patches. The chip gave 8.9 ms. One patch gave exactly 0 and was thrown out. We calculated with the best case of every part. Since then, planned amounts are divided by 2.5 before anything is built on them.

## Traps we fell into

- Two engines at the same time fill the graphics memory, and the screen freezes.
- A chat that was saved and loaded again was thrown away by the engine after a restart, once add-ons were in use. One tiny request before loading fixes it. So every new engine is tested the way the app uses it: save, stop, start, load, next message.
- "Same words as before" is only a fair test if both sides make the same guesses. Rounding differs with the number of columns computed together, in the original engine too.
- As long as a chat is shorter than 2,048 tokens, llama.cpp goes back to its last saved point and reads everything since again, although all of it is still in memory (found on 30 December in b13614, not repaired yet).

## Building it

`engine/README.md` has the steps and all result tables. `v1-v2` is the first version, `later-patches` the parts of v23 and v24, `v25` the newest attention routine.
