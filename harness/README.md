# Muse harness

An agent program built for one model on one laptop: Muse Glimmer 1.5 30B on its own engine.

## The app

`python install.py` copies the program to `.muse-harness/app` in your user folder and puts a **Muse** shortcut on the desktop and in the start menu. Run it again after changes here to update; `python install.py --remove` takes it away and keeps your conversations.

Eject Muse in LM Studio before you start the app, because two copies don't fit in memory. Closing the window stops Muse and frees the memory.

- **Folder**: every conversation works in one folder. Several conversations can be open; one of them works at a time, the others wait their turn.
- **How free Muse is**: *Only look* changes nothing, *Ask first* shows every change before it happens, *Work freely* asks only for the risky things listed under Safety.
- **While Muse works** you can add a message, answer its questions, or stop it (Esc).
- **Side panel** (Ctrl+J): plan, changed lines per file, preview of web pages and pictures, programs left running, and what Muse remembers.
- **Undo**: "Undo from here" on one of your messages takes back every edit Muse made since then. Changes made by programs that Muse ran are not covered.
- **Helpers**: Muse can send several helpers to look things up at the same time. They only read. New files that don't depend on each other are written at the same time too.
- **Second shift** (switch at the bottom left, off at first): while you read an answer, the chip has nothing to do. Then a second Muse does the same job without knowing the answer. If the two contradict each other, it looks at the source and tells you which one is right, or asks you when neither can be proven. For a changed Python function it writes the function a second time, and a program finds an input on which the two differ. After that it gets to know the folder, one piece of a file after the other, and writes notes; your later messages get the notes that fit. Each note is tied to exact words of a file and drops out by itself when these words are gone, and only changed places are read again. It only looks, changes nothing, and stops as soon as you write. By itself it works only on mains power and not beside a full-screen game. "Check this answer" starts it by hand.
- Under each answer stands what it is based on: files looked at, programs run, web lookups, or only Muse's memory.
- `@` names a file, `/` uses a saved instruction (`/review`, `/test`, `/explain`, `/page`). Your own: put `name.md` in `.muse-harness/commands`; its first line is the description.
- Drop files on the window to attach them. Muse reads PDF, Word, Excel, PowerPoint and notebooks. In a long book it looks up only the passages that fit the question. It can't see pictures.

Only this computer can reach the app: it listens on 127.0.0.1, and every request needs a secret key that is new at each start. The phone works the other way round: the app asks Telegram for messages from you.

## From your phone

**Phone** at the bottom left of the window connects a Telegram chat, so that you can text Muse from anywhere.

1. In Telegram, open **@BotFather** (blue tick), send `/newbot`, choose a name and a username that ends in "bot".
2. Paste the key it gives you into the Phone window and press Connect. The key is kept encrypted for your Windows user. Tell it to nobody.
3. Open your new bot, press Start and send the code from the Phone window. From then on Muse obeys only you there.

Write what Muse should do; the answer comes back into the chat. Permission requests and questions come with buttons. Files up to 20 MB can be sent to Muse. `/new`, `/folder`, `/list`, `/status`, `/stop`, `/file name`, `/sleep` and `/help` are understood.

- The laptop must be on and online. With a closed lid it sleeps; what you wrote more than 15 minutes before it wakes up is not carried out, and Muse tells you so.
- While it is connected, closing the window does not end Muse. **Quit Muse** in the Phone window does. Without work it frees its memory after 20 minutes.
- Messages, answers and files pass through Telegram's servers, so keep passwords out of the chat.
- Lost your phone? **Remove phone** cuts it off at once, and `/token` at BotFather gives your bot a new key.

## In a terminal

Open a terminal in the folder you want to work in:

```
path\to\muse-harness\muse.bat                 chat
path\to\muse-harness\muse.bat -p "task"       one task, then exit
path\to\muse-harness\muse.bat --stop          free the memory now
```

While chatting: `/undo` takes back the last file change (if the file was changed again since, that newer version is kept in the session folder), `/new` starts over, `/stats` shows the speed, `/lessons` shows what earlier sessions learned in this folder (commands that failed and what worked instead, missing programs, test commands; no output, nothing that looks private) and `/forget` deletes it, `/stop` closes and frees the memory, Ctrl+C stops an answer.
`--think low|medium|high|xhigh` sets how long Muse thinks, `--minutes 10` limits a task.

A file called `MUSE.md` in your work folder is given to Muse at the start of every conversation: put lasting rules and facts there.

## What it does for Muse

| Problem on this laptop | What the harness does |
|---|---|
| Muse reads only about 100 tokens a second | Results are cut to about 1,300 tokens, with the full text kept in a file; a single very long line is shortened so that it doesn't hide the rest. History only grows at the end, so nothing is read twice. A repeated result is sent as one line. |
| Reading the start prompt takes 12 s | Its processed form is kept on disk: 0.2 s |
| Muse would spend its first steps looking around | The file list is in the first message |
| Small models stop too early | When Muse wants to finish, the harness checks: was anything run after the last change, do the files named in the task exist, did the last command fail? Muse then compares its work with the task once. |
| A small change quietly breaks something else | `compare` runs the old and the new version of a changed Python function on about 300 varied inputs and shows the shortest one where they differ. Whether that was wanted, Muse checks against the task. |
| Small models go in circles | Notes after 3 identical calls or 3 failures in a row |
| Long conversations fill the memory | When less than 24,000 tokens (or 28%) are left, Muse writes notes for itself; the full history stays on disk and can be searched |
| Old results take up room and slow everything down | The app cuts them out of Muse's memory without reading the rest again: 0.5 to 5 s instead of about a minute, tested with facts before and after the cut. The full text stays on disk. |
| Long thinking | The highest level by default, up to 12,000 tokens per step, and less when the conversation leaves less room, together with one sentence in the start text that asks for efficient thinking. Measured with Muse 1.5: on the same 23 puzzles 816 tokens instead of 1,075 at "high", all right both ways; one bug hunt took 381 seconds instead of 434. Without the sentence the highest level needed 1,137 tokens on 24 puzzles and missed one. |
| Muse forgets between sessions | Commands that failed in a folder and what worked instead, programs that don't exist, and the test command are shown at the next start there |
| Web pages are long, reading is slow | `web` takes a question, asks several open sources at the same time (Wikipedia, Stack Overflow, MDN, arXiv, GitHub, Hacker News links), opens the best pages and hands over only the passages that fit: 14 of 16 test questions answered with about 650 tokens each. With a key of your own in the environment variable `BRAVE_API_KEY` it searches the whole web as well. |
| Muse sometimes makes up names and numbers | The engine reports words that were a close call. If a name or number in an answer was one, Muse looks it up before you see the answer. |
| Muse sometimes misspells a long name it wrote correctly before | The engine remembers the names in the conversation and helps when Muse is unsure in the middle of one: 73 of 88 weak spots right instead of 22 |
| Filling graphics memory freezes the screen for a moment | Before it starts, the app measures what is in use, takes only as many lanes (1 to 4) as fit with a reserve, and says so if there is no room |
| Windows gives the graphics chip only 57% of the memory | At every start the app takes the longest conversation that fits, from 32k to 256k tokens; every 1,000 tokens need about 9 MB (calculated). With the default limit that is 32k to 64k. With a higher one in Intel Graphics Software (Shared GPU Memory Override, 70%) up to 256k, if enough normal memory is free. `MUSE_CTX` sets a fixed length. |

Tools: `bash`, `read`, `edit`, `write`, `compare`, `search`, `web`, plus `find_tools` and `use_tool`, which reach every tool server in LM Studio's `mcp.json` without adding them to the prompt.

## Safety

These need your OK first: deleting outside the work folder, throwing away git work, pushing or publishing, sending data to another computer, installing software, changing Windows settings, stopping programs, changing files outside the work folder, and each LM Studio tool server. With `-p` they are refused. Files with secrets (`.env`, keys, `.ssh`) are refused when a tool or command names them; a command that searches a whole folder could still show their contents.

This prevents accidents. It is not a sandbox: a program that Muse writes and runs can do anything you can.

`compare` runs code too, so it needs the same OK as a command. It runs both versions of the whole file, code outside of functions included, up to five times. Its processes get 512 MB of memory, 2 seconds per input and an empty folder, and Python code in them can't write files, start programs, use the network or call Windows through `ctypes`. Windows itself doesn't block any of this here, so a compiled package could still get around it, and an installed package may use `ctypes` while it is imported.

## Files

`app.py` the app's server and conversations, `ui/` its window, `desk.py` the tools only the app has, `shift.py` the second shift, `commands/` saved instructions, `install.py` the installer.
`muse.py` screen and commands for the terminal, `docs.py` reading documents, `agent.py` the loop, `tools.py` the tools, `compare.py` old against new version of a function, `vary.py` its varied inputs, `safety.py` what needs an OK, `engine.py` the engine, `job.py` running programs, `extra.py` LM Studio's tools, `remote.py` texting from the phone.
`browse.py` the thrifty web search and reader; alone it is a tool server for LM Studio. `lessons.py` what earlier sessions learned. `engine/` the files of engine v2.
Sessions, saved start prompts and the engine's log are in `.muse-harness` in your user folder.

The trained add-on (Concise by detectivevoke and Pi-Agent tools by jamesarslan, both Apache 2.0, joined into one file) is `.muse-harness/add-on.gguf`. The engine takes it at its next start; rename the file and Muse is the plain one again. It needs engine v24.

Tests: `python -m pytest -q tests`. Measuring: `python bench/run.py results.jsonl full,plain all`, the web search with `bench/web_bench.py`, doubtful answers with `bench/doubt_bench.py`, the second shift with `bench/shift_bench.py`.

`lab/` does the same on Kaggle's free GPUs with about ten agents at once: `build_lab_notebook.py` makes the notebook. `lab/practice.py` makes practice jobs by putting small bugs into real Python packages; the packages' own tests decide whether Muse repaired them.

Self-improvement: every test run is recorded (`lab/tape.py`). `lab/loop.py` plays the recordings against a changed copy of the harness; Muse is needed only from the first question on that differs. `lab/gate.py` keeps a change only if it is proven better. `lab/evolve.py` runs this round after round, with Muse proposing the changes (`lab/selfwork.py`); only on Kaggle.
