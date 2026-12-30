# Train Muse in its own harness, browser included (27 December 2026)
User's wishes: "Can't we just train it on our browser mcp"; "a very efficient agent harness so it would test high marks in all tests". Researched without helpers. Nothing built or started.
[R] read in the paper, [S] only seen in a search summary, [G] my estimate.

## What a harness is worth
- [R] Fair comparison with repeats, seven models, three harnesses (2610.04433): none leads everywhere; most differences 2 to 5 points, as large as chance between two equal runs. Qwen3.8-27B, 447 repair jobs: the AI assistant Code 78.2, mini-SWE-agent 79.3, OpenCode 70.1. So a BAD fit costs 8 to 9 points.
- [R] Claude Haiku 4.5, Terminal-Bench 2 (2603.28052): the AI assistant Code 27.5, best automatically searched harness 37.6.
- [R] Harness improved automatically, moved unchanged to other models (2604.25850): +2.3 to +10.1, weaker models gain more. Single parts against 69.7: memory 75.3, tools 73.0, checks around the run 71.9, longer system prompt 67.4 (worse).
- [R] Searching without brakes learns the test by heart; with brakes (few changes at once, useless ones removed): up to +6.0 on its own tasks, up to +4.3 on foreign ones, 30% fewer words (2609.24972).
- [R] A harness makes reachable tasks more reliable; on hard tasks the bigger model wins again when both get many tries (2610.27889).
- [S] Gemini 4 Neon, SWE-sweep: 12.8% in mini-SWE, 39.0% in Antigravity. Google's own numbers; the model was trained together with that harness. Other models gained far less from their own harness or lost.
- [S] Muse Glimmer 1.5, Terminal-Bench 4.1: 34.8 to 34.9 in mini-swe-agent.

**Conclusion:** harness alone perhaps +3 to +10 points [G]. The big jump needs model and harness trained for each other.

## What training on the browser is worth
- [R] Cirrus-Search-35B (2612.28290), from Qwen3.5-35B-A3B: own exam 17.5 -> 46.8 after imitation -> 69.6 -> 73.1 after two rounds of reward training; BrowseComp 61.0 -> 85.6. But: 600 updates of 64 runs = 38,400 runs of a TEACHER, plus large reward training, plus a local web of 645 million pages.
- [R] BrowserAgent 7B (2510.10666): imitation, then training on its own correct runs: about 20% better than Search-R1 on multi-step questions. A memory of findings helped.
- We: own correct runs only, about 1,000 [G]. So expect a part of that gain, not all of it.

## Plan
**A. Fair start value.** 40 jobs never used for tuning (20 repairs, 10 terminal, 10 look-up). Muse in our harness and in mini-SWE-agent, each twice. About 5 h Kaggle [G]. If ours is not ahead, repair the harness first.
**B. Harness, one part at a time**, kept only if it helps on the 40 jobs or saves 15% of the words without loss:
 1. run the known tests after every change (built: `retest`), stop when green, checkpoint;
 2. short thinking first, highest level after a failed check (2610.34491: 73.0 -> 84.3 for Kimi K3). The user wants no loss of useful intelligence: full thinking stays for hard jobs;
 3. look up first, notebook of checked facts with source;
 4. four tries where a real test decides (24b/24c).
 No longer system prompt. No tuning on public test tasks.
**C. Training runs in exactly this harness**, same tool names and wording as in the app:
 - a fixed copy of pages (Wikipedia, documentation), so that answers can be checked and nothing changes underneath;
 - questions Muse gets wrong without looking up, answer present in the pages; about 1 in 8 has NO answer there, right reply "not known";
 - 4 runs each; keep correct ones that opened the page with the answer; few words preferred;
 - a wrong step that was repaired stays in the text but is not trained on (as Cirrus did);
 - mix: repairs, look-ups, exploring (childhood part 2) in one small add-on.
**D. Marks, fixed now:** on unseen questions at least 10 points more right, made-up answers at least a third fewer, no more words; repairs and general exam no more than 5 points down. Otherwise the add-on is not used.

## Limits
- "Better than most AIs in all tests" is not promised. Realistic aim: best uncensored model of its size, and ahead of bigger models that run in an ill-fitting harness.
- Public leaderboard: Terminal-Bench 2.1 takes no community entries at present [S].
- Test programs from outside run only on Kaggle/Colab.
