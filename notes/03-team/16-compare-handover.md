# Handover: `compare`, old against new version of a changed Python function (25 December)

**State:** in the source folder `muse-harness` only. NOT installed; the user decides. The 12 findings of the review are repaired in the source, but `tests/test_compare.py` (62 tests now, 22 of them new) has NOT been run since: auto mode blocked it. **Run it before anything else:** `python -m pytest -q tests/test_compare.py`. The six other test files: 308 passed [M]. Before the repair all 345 had passed. Never tried with Muse itself.

## What was built
- `compare.py` (new): finds inputs, runs both versions, writes the answer. `vary.py` (new): exact copy of `Invention of 24 December/second/vary.py`.
- `tools.py`: tool `compare(path, function, calls)`, one hint line after an edit or write that changed an existing Python function (once per function and task), and `check()`: the secret and risk questions that stood in `bash`, now used by both. `desk.py`: the look/ask/work question moved from `bash` to `check`, so `compare` meets the same one. `job.py`: optional memory limit. `agent.py`: remembers where the current task began. `install.py`, `README.md`, `ui/app.js`: file list, text, label.

## How it works
- **Old version:** the undo copy from the start of the current task. If the file was not changed in this task, or only in comments: the first copy of the conversation. The answer names which one, and says when earlier changes to the function are left out. (Undo copies go through all tasks until the app is closed; a new file has none.)
- **Inputs:** plain calls in the file, its docstrings and tests (`parametrize` too), else type hints and defaults, plus values the function compares with; varied to about 300, plus about 15 per default value that leave this argument out. With none of these it says so and asks for `calls="f(...)"`.
- **Runs:** old, new, old again (random results show up), then the shortest difference alone. Compared: result, kind of error, arguments and object afterwards, printed text, and the module's own lists, dicts and sets (up to 3000 values; the first difference counts).
- **While loading:** an error that only the new file has means "can't be run"; blocked actions, errors of both versions and top-level code that ran are named. Stop, slow loading and inputs that never ran have their own texts. "Says little" when fewer than 10 inputs ran or all results are the same.
- **Cost** (before the repair; answers are now a line longer, times not measured again)**:** description 22 words, whole entry 395 characters (about 100 tokens [G], 4 characters each); hint about 15 tokens; typical answer 170 to 240 characters, about 45 to 60 tokens [G]. 0.4 s per check for small functions, about 9 s when the new version never ends [M].

## Measured, on my own small functions only [M]
- 20 planted slips, 8 clean-ups. 120 inputs: 17 found; 300: 19; 600: 19. False alarms 0 of 8 each time. I chose 300 after seeing this, so it is no independent test.
- The missed one differs only for quantity 0, while the example calls had 2 to 9. "Same behaviour" is evidence, not proof.
- The 49 of 49 and 0 of 24 belong to the inventor's program and were not repeated for this one.

## What it cannot judge
- Says "not compared" and why: no usable inputs, random results, files, network, other programs, keyboard, async functions, an old version that fails or is too slow on everything.
- Only adds a note: clock (another day is not tried), file checks such as `exists`, environment variables (empty), `global`, objects with earlier calls (always a fresh object), results of which only the type can be seen, other changed files (both versions use the new one).
- Says nothing about: module lists or dicts above 3000 values or that only one version has, fields of a class made from dict or list, a changed text of an error (only its kind counts), floats that differ after 12 digits.

## Limits on Windows
- Held by Windows (job object): 512 MB for the process and its child, at most 2 processes, everything ends with the job. Held by the program: 2 s per input, 15 s to load, 20 s per run. Printed text and results are cut.
- NOT given by Windows here: no network, no file access, another user. A watcher inside Python blocks these for Python code; a compiled package can get around it. It is not a sandbox.

## Traps
- A new tool changes the start text: the saved start prompt is built once more after an install.
- The whole file goes through the risk check, so a file that merely mentions a disk or git command from the list in `safety.py` asks for an OK, although `python file.py` would not. In "Ask first" the user sees the changed lines first, then the new and the old version; above 20,000 characters the text is cut and says so.
- Changes made by a command (`sed`, a script) are not kept, so there is no old version.
- The user's "go on" starts a new task: then only the changes since that message are compared, and the answer says so.
- `ctypes` is blocked while loading, for the file and its neighbours; installed packages may still use it while they are imported.
- Top-level code of the file runs, except bare calls of its own functions such as `main()`. Variables that Muse exported and an activated venv are not used.

## Also repaired: rights of the helpers
Helpers' `bash` ignored "look only" and "ask first" (`desk.py`, `app.py`). Now they follow the mode of their conversation, also when it changes meanwhile; in "ask first" the user gets the question. **The installed copy still has this hole.**

## Open
- The new checks inside the closed process (`ctypes`, module lists, load errors) were only checked in parts, without starting it.
- Does Muse call it, understand the answer, and leave wanted changes alone? Needs the engine: tasks with and without the tool.
- A repeat of the inventor's 49 + 24 cases with this version (Kaggle, not the laptop).
