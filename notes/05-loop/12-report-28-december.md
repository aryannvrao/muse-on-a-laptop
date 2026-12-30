# Muse: report of 28 December, 14:10

**In one line:** Muse is not smarter yet today, but a clearly faster engine is installed, several ideas are ruled out, and the tools for the first real learning round are built. That round is planned for tonight.

## What came out

| Test | Result | What it means |
|---|---|---|
| New engine (v25) in a long chat, two runs each | Reading at 57,000 tokens: 112 instead of 56 a second. At 7,000 tokens: 147 instead of 132. Writing: about 7% faster on average | Better. All 8 hidden facts found in every run, same memory. Checked: it goes to sleep and wakes up correctly. **Installed at 15:02** |
| A third add-on (LongHorizon) | 75.0% of 60 tasks solved, against 76.7% with your two and 73.3% with none | No gain. Your two stay |
| Nine small ideas for how Muse works | Two did nothing or slight harm, seven too close to call | Nothing to install |
| Workbench (Muse may run its own tests while solving) | 67.5% against 68.1% | Dropped |
| Harder exam | Muse solved 18 of 57 hard contest problems, 20 with LongHorizon | A good ruler: there is room to grow, and the difference is within chance |
| Long thoughts | 75 of 115 answers on that exam were cut off at 16,000 tokens. Your app ends every thought at 12,000 | Perhaps the app stops Muse too early. Tonight's first test |
| Learning from its own tries (first practice) | 171 tries at 43 problems, 115 right | Enough to see that the way is open, too few to learn from |
| Training program | All four checks passed on a small test model | Second check, with the library Muse needs, is waiting on Kaggle |

## Tonight
1. **Longer thinking** (up to 18.5 units): does Muse solve more hard problems if it may think up to 24,000 tokens, and do your two add-ons help there?
2. **First learning round** (up to about 47 units): Muse practises, trains on its own right and wrong tries, and sits the exam against its old self. It is kept only if it is clearly better.

You have 173 units. Both need a big card to be free, and the laptop on, plugged in and open.

## What I expect
My best guess for the first round is 2 to 3 points on hard problems, and it may be zero.

## Added at 15:15
- **A mistake of mine, repaired:** since the add-ons went in on 27 December, Muse read a whole chat again after every start or sleep. In my test chat the wait is now 1.4 instead of 40 seconds. The longer the chat, the more you gain.
- **First learning test lost:** the connection to Google broke after 35 minutes (1.4 units). Runs now go on without the connection.
- **"Stop or go"** is being tried on Colab, with an independent repeat on Kaggle.

## Added at 15:50: a new idea and the old ones
- **What I saw** in 171 of Muse's own answers to contest problems: in all 115 right ones Muse says at some point that its solution stands, on average after about 42% of the thinking. 57% of all words come after that, and it almost never takes anything back.
- **New idea, "say it, prove it, stop":** at that point a side lane writes the program and the machine runs the task's examples. If they pass, Muse stops. If not, it thinks on from the same word. It needs no training. It mainly makes Muse faster; it makes it smarter only where the 12,000-token limit cuts off a thought that already had the answer.
- **Not known yet:** whether the program is really right at that point. Test 1 tonight measures it. It lives if Muse solves at most 2 points fewer with at most 75% of the words.
- **Dead today:** cutting wrong turns out of the thinking. Right answers have almost none.
- **Old ideas:** the early bell, the impatient twin and the puzzle book come back in this new form. The thinking dial is next, for tasks without examples. Loops, louder layers and steering stay dead.
- **Learning round 2b is built:** it trains Muse on exactly these stopping points. It runs only if "stop or go" wins its small test.
