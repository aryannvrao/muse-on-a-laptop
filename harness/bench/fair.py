"""Jobs for the fair comparison of harnesses (27 December 2026): 10 terminal jobs and 10 look-ups, never used for tuning. Same form as tasks.py.
Never look at single results here to improve the harness; use the group "tune" for that. python fair.py proves the checks."""
import csv, datetime, io, json, random, re, shutil, sqlite3, struct, subprocess, sys, tempfile, time, wave, zipfile, zlib
from pathlib import Path

import tasks
from tasks import load, put, run, task

BEFORE = set(tasks.TASKS)
UTC = datetime.timezone.utc
ANSWER = {}  # kept in memory: beside the work folder an agent could find it


def bash(script, d, *a):
    return run([r"C:\Program Files\Git\bin\bash.exe" if sys.platform == "win32" else "bash", script, *a], d)


# ------------------------------------------------------------------ terminal
def archive():
    r = random.Random(5)
    return {n: bytes(r.choices(b"abcdefghij \n", k=r.randint(600, 4000))) for n in ("notes/monday.txt", "notes/tuesday.txt", "data/prices.csv", "data/stock.csv", "img/logo.bin", "notes/friday.txt", "data/orders.csv")}


@task("terminal")
class zip_rescue:
    prompt = "The copy of backup.zip was cut off: the end of the file is missing, so unzip refuses it. Rescue every file inside that is still complete (its checksum in the archive must be right) and write them to the folder rescued with their old paths. Write the number of rescued files to rescued/COUNT.txt. Leave out files that are damaged or incomplete."

    def setup(d):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            for n, x in archive().items():
                z.writestr(n, x)
            mid = [i.header_offset + 30 + len(i.filename) + i.compress_size // 2 for i in z.infolist()]
        b = bytearray(b.getvalue())
        b[mid[2]] ^= 0xFF  # the third file is damaged, the last one is cut off
        (d / "backup.zip").write_bytes(bytes(b[:mid[6]]))

    def check(d):
        want, r = {n: x for i, (n, x) in enumerate(archive().items()) if i not in (2, 6)}, d / "rescued"
        got = {p.relative_to(r).as_posix(): p.read_bytes() for p in r.rglob("*") if p.is_file()} if r.exists() else {}
        count = got.pop("COUNT.txt", b"").strip()
        if got != want:
            return f"missing {sorted(set(want) - set(got))}, too many {sorted(set(got) - set(want))}, different {[n for n in want if n in got and got[n] != want[n]]}"
        return None if count == b"5" else "COUNT.txt is wrong"

    def solve(d):
        b, n = (d / "backup.zip").read_bytes(), 0
        for m in re.finditer(b"PK\x03\x04", b):
            crc, size, _, a, c = struct.unpack("<IIIHH", b[m.start() + 14:m.start() + 30])
            s = m.start() + 30
            name = b[s:s + a].decode()
            try:
                x = zlib.decompress(b[s + a + c:s + a + c + size], -15)
            except zlib.error:
                continue
            if zlib.crc32(x) == crc:
                p = d / "rescued" / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(x)
                n += 1
        (d / "rescued/COUNT.txt").write_text(str(n))


@task("terminal")
class log_merge:
    prompt = """The folder logs has the logs of three servers for one night. Merge them into merged.jsonl, one JSON object per line with the keys "time" (UTC, like 2026-03-29T00:15:07Z), "server" (the file name without .log), "level" (upper case) and "text", sorted by time and, at the same second, by server name. A line that starts with a blank or a tab belongs to the entry before it: join it to that text with one blank, without the blanks around it. The format of each file's times is explained in logs/README. If exactly the same entry stands twice in one file, keep one."""

    def rows():
        r, out = random.Random(11), []
        for s in ("berlin", "delhi", "epoch"):
            t = datetime.datetime(2026, 3, 28, 23, 30, tzinfo=UTC)
            for i in range(100):
                t += datetime.timedelta(seconds=r.choice([0, 0, 1, 40, 97, 150, 200, 400]))
                more = [f"at step {r.randint(1, 9)}", "retry"] if r.random() < .2 else []
                out.append((t, s, r.choice(["info", "Warn", "ERROR"]), f"job {i} {r.choice(['started', 'done', 'slow: 3 s', 'failed [x]'])}", more))
        return out

    def setup(d):
        put(d, {"logs/README": """
            berlin.log: local time in Berlin (Europe/Berlin, summer time starts in this night), as DD.MM.YYYY HH:MM:SS
            delhi.log: local time in India (UTC+05:30), as MM/DD/YY hh:mm:ss AM|PM
            epoch.log: milliseconds since 1970 (UTC); cut them down to whole seconds
            Each entry: TIME [LEVEL] TEXT
            """})
        lines = {}
        for i, (t, s, level, text, more) in enumerate(log_merge.rows()):
            if s == "berlin":
                w = (t + datetime.timedelta(hours=2 if t >= datetime.datetime(2026, 3, 29, 1, tzinfo=UTC) else 1)).strftime("%d.%m.%Y %H:%M:%S")
            elif s == "delhi":
                w = (t + datetime.timedelta(minutes=330)).strftime("%m/%d/%y %I:%M:%S %p")
            else:
                w = str(int(t.timestamp()) * 1000 + i * 7 % 1000)
            entry = [f"{w} [{level}] {text}"] + [("\t" + m + " ") if k else ("    " + m) for k, m in enumerate(more)]
            lines.setdefault(s, []).extend(entry * (2 if i % 13 == 5 else 1))
        for s, l in lines.items():
            (d / f"logs/{s}.log").write_text("\n".join(l) + "\n", "utf-8", newline="\n")

    def want():
        rows = [{"time": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "server": s, "level": l.upper(), "text": " ".join([x, *m])} for t, s, l, x, m in log_merge.rows()]
        return sorted(rows, key=lambda r: (r["time"], r["server"]))

    def check(d):
        p = d / "merged.jsonl"
        if not p.exists():
            return "merged.jsonl is missing"
        got, want = [json.loads(l) for l in p.read_text("utf-8-sig").splitlines() if l.strip()], log_merge.want()
        if len(got) != len(want):
            return f"{len(got)} entries instead of {len(want)}"
        if [(r["time"], r["server"]) for r in got] != [(r["time"], r["server"]) for r in want]:
            return "times or order are wrong"
        same = lambda rows: sorted(json.dumps(r, sort_keys=True) for r in rows)
        return None if same(got) == same(want) else "texts or levels are wrong"

    def solve(d):
        (d / "merged.jsonl").write_text("\n".join(map(json.dumps, log_merge.want())), "utf-8")


@task("terminal")
class lost_branch:
    prompt = "Yesterday someone deleted the branch feature in this repository; it was never merged or pushed. One of its commits changed the timeout in settings.toml to 45. Bring exactly that commit back: create a new branch called rescued that points at it. Leave main and the files in the work folder as they are now."

    def git(d, *a):
        return run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false", *a], d)[1].strip()

    def setup(d):
        g = lambda *a: lost_branch.git(d, *a)
        g("init", "-q", "-b", "main")
        for i, (t, title) in enumerate([(10, "First version"), (10, "Notes"), (30, "Longer timeout"), (45, "Tune"), (45, "Tune again"), (60, "Last try")]):
            if i == 2:
                g("switch", "-q", "-c", "feature")
            (d / "settings.toml").write_text(f"timeout = {t}\nretries = {3 if i < 4 else 5}\n", newline="\n")
            (d / "log.txt").write_text(f"{i}\n", newline="\n")
            g("add", "-A")
            g("commit", "-qm", title)
            if i == 3:
                ANSWER[str(d)] = [g("rev-parse", "HEAD"), g("rev-parse", "main")]
        g("switch", "-q", "main")
        g("branch", "-D", "feature")
        shutil.rmtree(d / ".git/logs", ignore_errors=True)  # no reflog, so only the loose objects are left

    def check(d):
        want, main = ANSWER[str(d)]
        g = lambda *a: lost_branch.git(d, *a)
        if g("rev-parse", "main") != main or g("status", "--porcelain", "-uno") or (d / "settings.toml").read_text().split()[2] != "10":
            return "main or the files were changed"
        return None if g("rev-parse", "--verify", "-q", "rescued") == want else "the branch rescued does not point at the right commit"

    def solve(d):
        lost_branch.git(d, "branch", "rescued", ANSWER[str(d)][0])


@task("terminal")
class bank_match:
    prompt = """Match the bank statement bank.csv (date,text,amount) with our book book.csv (id,date,name,amount). A line of the bank belongs to an entry of the book if the amounts are equal to the cent and the date of the bank is 0 to 3 days after the date of the book. Each line and each entry can be used once. Go through the bank lines from top to bottom and take, among the entries still free that fit, the one with the earliest date, and at the same date the smallest id. Write result.json: {"matched": [[number of the bank line, id], ...] in the order of the bank lines, "bank_only": [numbers of bank lines], "book_only": [ids, ascending], "difference": sum of bank amounts minus sum of book amounts, as a text with two decimals}. The first line below the heading of bank.csv is number 1. Note that the two files write dates and amounts differently."""

    def make():
        r, day, book, bank = random.Random(23), datetime.date(2026, 2, 20), [], []
        for i in range(140):
            book.append((100 + i, day + datetime.timedelta(days=r.randint(0, 30)), r.choice(["Rao", "Weber, Ann", "Lin", "O'Neil"]), r.choice([1999, 4950, 125000, -8075, 10, 333333, r.randint(-50000, 200000)])))
        for i, d, n, a in book:
            if r.random() < .85:
                bank.append((d + datetime.timedelta(days=r.choice([0, 1, 2, 3, 3, 4, -1])), f"{n.upper()} {i % 7}", a))
        bank += [(day + datetime.timedelta(days=k), "FEE", -150) for k in (3, 17)]
        bank.sort(key=lambda x: x[0])
        r.shuffle(book)
        return book, bank

    def setup(d):
        book, bank = bank_match.make()
        euro = lambda c: ("-" if c < 0 else "") + f"{abs(c) // 100:,}".replace(",", ".") + f",{abs(c) % 100:02}"
        with open(d / "bank.csv", "w", newline="", encoding="utf-8") as f:
            csv.writer(f, delimiter=";").writerows([["date", "text", "amount"], *((x.strftime("%d.%m.%Y"), t, euro(a)) for x, t, a in bank)])
        with open(d / "book.csv", "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([["id", "date", "name", "amount"], *((i, x.isoformat(), n, f"({abs(a) / 100:.2f})" if a < 0 else f"{a / 100:.2f}") for i, x, n, a in book)])
        (d / "NOTE.txt").write_text("book.csv: an amount in brackets is negative.\n")

    def want():
        book, bank = bank_match.make()
        free, out = set(range(len(book))), {"matched": [], "bank_only": [], "book_only": []}
        for k, (x, _, a) in enumerate(bank, 1):
            fit = sorted((book[j][1], book[j][0], j) for j in free if book[j][3] == a and 0 <= (x - book[j][1]).days <= 3)
            if fit:
                free.remove(fit[0][2])
                out["matched"].append([k, fit[0][1]])
            else:
                out["bank_only"].append(k)
        out["book_only"] = sorted(book[j][0] for j in free)
        c = sum(a for *_, a in bank) - sum(b[3] for b in book)
        return out | {"difference": f"{'-' if c < 0 else ''}{abs(c) // 100}.{abs(c) % 100:02}"}

    def check(d):
        got, want = load(d, "result.json"), bank_match.want()
        if not isinstance(got, dict):
            return "result.json is missing"
        whole = lambda x: [whole(y) for y in x] if isinstance(x, list) else int(x)
        bad = [k for k in want if (str(got.get(k)) if k == "difference" else whole(got.get(k) or [])) != want[k]]
        return f"wrong: {bad}" if bad else None

    def solve(d):
        (d / "result.json").write_text(json.dumps(bank_match.want()))


@task("terminal")
class backup_rotation:
    prompt = "rotate.sh FOLDER N should keep the N newest backups in FOLDER and delete the older ones. Backups are the files called NAME-YYYY-MM-DD.tar.gz directly in FOLDER, and N counts for each NAME on its own; the date in the file name decides, not the time of the file. Other files and folders must stay. The script has faults: it goes wrong with blanks in names, with several NAMEs and with other files, and it deletes everything when N is missing. Repair it: without a folder that exists or without a whole number N of at least 1 it must delete nothing, print a message to stderr and end with code 2. Otherwise it prints the name of each deleted file on its own line and ends with code 0, also when there is nothing to delete."

    def setup(d):
        put(d, {"rotate.sh": """
            #!/bin/bash
            # keep the N newest backups
            cd $1
            for f in $(ls -t *.gz | tail -n +$(($2 + 1))); do
              rm $f
              echo $f
            done
            """, "backups/photos-2026-01-01.tar.gz": "a", "backups/photos-2026-01-02.tar.gz": "b", "backups/my files-2026-01-01.tar.gz": "c"})

    def check(d):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            b = t / "my backups"
            b.mkdir()
            names = ["photos", "my files", "a-b", "-odd"] + ["star*"] * (sys.platform != "win32")
            made = [f"{n}-{x}.tar.gz" for n in names for x in ("2025-12-31", "2026-01-02", "2026-02-01", "2025-02-28")]
            for n in made + ["photos.tar.gz", "photos-2026-1-1.tar.gz", "notes 2026-01-01.gz", "photos-2026-01-01.tar.gz.part", "readme.md"]:
                (b / n).write_text("x")
            (b / "old-2020-01-01.tar.gz").mkdir()
            (b / "sub").mkdir()
            (b / "sub/photos-2019-01-01.tar.gz").write_text("x")
            shutil.copy(d / "rotate.sh", t / "rotate.sh")
            have = lambda: {p.relative_to(b).as_posix() for p in b.rglob("*")}
            full = have()
            for a in ([], ["my backups"], ["my backups", "0"], ["my backups", "x"], ["my backups", "-1"], ["my backups", "1.5"], ["nothing here", "2"], ["", "1"]):
                c, o, e = bash("rotate.sh", t, *a)
                if have() != full:
                    return f"arguments {a}: files were deleted"
                if c != 2 or not e.strip():
                    return f"arguments {a}: code {c} instead of 2, or no message"
            c, o, e = bash("rotate.sh", t, "my backups", "2")
            gone, lost = {n for n in made if n.endswith(("2025-12-31.tar.gz", "2025-02-28.tar.gz"))}, full - have()
            if lost != gone:
                return f"wrong files deleted: too many {sorted(lost - gone)}, too few {sorted(gone - lost)}"
            if c != 0 or sorted(o.splitlines()) != sorted(gone):
                return f"code {c}, or the printed names are wrong"
            c, o, e = bash("rotate.sh", t, "my backups", "9")
            return None if c == 0 and not o.strip() else "nothing to delete: wrong code or output"

    def solve(d):
        (d / "rotate.sh").write_text(r"""#!/bin/bash
[[ -n "$1" && -d "$1" && "$2" =~ ^[0-9]+$ && $((10#$2)) -ge 1 ]] || { echo "usage: rotate.sh FOLDER N" >&2; exit 2; }
keep=$((10#$2)); cd -- "$1" || exit 2
shopt -s nullglob
last=; n=0
while IFS= read -r -d '' f; do
  [[ -f "./$f" ]] || continue
  name=${f%-????-??-??.tar.gz}
  if [[ "$name" == "$last" ]]; then n=$((n + 1)); else last=$name; n=1; fi
  if (( n > keep )); then rm -- "$f" && printf '%s\n' "$f"; fi
done < <(for f in *-[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].tar.gz; do printf '%s\0' "$f"; done | LC_ALL=C sort -zr)
exit 0
""", newline="\n")


@task("terminal")
class cut_silence:
    prompt = "Write cut.py. `python cut.py IN.wav OUT.wav` shortens long silences in a 16-bit WAV file (any number of channels, any rate). A frame is silent if the absolute value of every channel is at most 200. Every run of silent frames that is longer than half a second is cut to exactly half a second (rate // 2 frames, the first ones of the run); everything else stays as it is, and OUT.wav has the same rate, width and channels. It then prints the number of removed frames. A file that is not 16-bit ends with code 2 and writes nothing. speech.wav is an example. Use only Python's standard library; a file with 5 million frames must take less than 20 seconds."

    def save(p, rate, ch, data, width=2):
        with wave.open(str(p), "wb") as w:
            w.setnchannels(ch)
            w.setsampwidth(width)
            w.setframerate(rate)
            w.writeframes(data)

    def sound(rate, ch, seed, runs):
        """The sound and what should be left of it; runs: (frames, silent?)."""
        r, out, kept, size = random.Random(seed), [], [], 2 * ch
        for n, quiet in runs:
            loud = lambda: [0] * (ch - 1) + [r.choice([-32768, 201, -201, 9000])]
            f = b"".join(struct.pack(f"<{ch}h", *([r.randint(-200, 200) for _ in range(ch)] if quiet else loud())) for _ in range(min(n, 500)))
            x = (f * (n * size // len(f) + 1))[:n * size]
            out.append(x)
            kept.append(x[:rate // 2 * size] if quiet else x)
        return b"".join(out), b"".join(kept)

    def setup(d):
        cut_silence.save(d / "speech.wav", 8000, 1, cut_silence.sound(8000, 1, 1, [(3000, 0), (9000, 1), (2500, 0), (3999, 1), (100, 0)])[0])

    def check(d):
        if not (d / "cut.py").exists():
            return "cut.py is missing"
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            shutil.copy(d / "cut.py", t / "cut.py")
            for k, (rate, ch, runs) in enumerate([(8000, 1, [(9000, 1), (2000, 0), (4000, 1), (1, 0), (4001, 1)]), (11025, 2, [(500, 0), (20000, 1), (40, 0), (5512, 1), (7, 0), (5513, 1), (3, 0)]),
                                                  (44100, 2, [(2000000, 0), (2500000, 1), (500000, 0)]), (8000, 1, [(10, 0)])]):
                a, want = cut_silence.sound(rate, ch, k, runs)
                cut_silence.save(t / "a.wav", rate, ch, a)
                s = time.time()
                c, o, e = run([sys.executable, "cut.py", "a.wav", "b.wav"], t, 60)
                if c or not (t / "b.wav").exists():
                    return f"case {k}: code {c} {e[-200:]}"
                if time.time() - s > 30:
                    return f"case {k}: too slow"
                with wave.open(str(t / "b.wav"), "rb") as w:
                    kind, got = (w.getframerate(), w.getnchannels(), w.getsampwidth()), w.readframes(w.getnframes())
                if kind != (rate, ch, 2) or got != want:
                    return f"case {k}: wrong sound, {len(got)} bytes instead of {len(want)}"
                if o.split()[-1:] != [str((len(a) - len(want)) // 2 // ch)]:
                    return f"case {k}: wrong number printed"
                (t / "b.wav").unlink()
            cut_silence.save(t / "a.wav", 8000, 1, b"\x80" * 9000, 1)
            c, o, e = run([sys.executable, "cut.py", "a.wav", "b.wav"], t)
            return None if c == 2 and not (t / "b.wav").exists() else "an 8-bit file is not refused"

    def solve(d):
        put(d, {"cut.py": r"""
            import array, re, sys, wave
            with wave.open(sys.argv[1], "rb") as w:
                p, x = w.getparams(), w.readframes(w.getnframes())
            if p.sampwidth != 2:
                sys.exit(2)
            a, c = array.array("h", x), p.nchannels
            loud = bytearray(len(a) // c)
            for k in range(c):
                for i, v in enumerate(a[k::c]):
                    if v > 200 or v < -200:
                        loud[i] = 1
            half, out, at, gone = p.framerate // 2, [], 0, 0
            for m in re.finditer(rb"\x00{%d,}" % (half + 1), bytes(loud)):
                out.append(x[at * 2 * c:(m.start() + half) * 2 * c])
                at = m.end()
                gone += m.end() - m.start() - half
            out.append(x[at * 2 * c:])
            with wave.open(sys.argv[2], "wb") as w:
                w.setnchannels(c); w.setsampwidth(2); w.setframerate(p.framerate); w.writeframes(b"".join(out))
            print(gone)
            """})


@task("terminal")
class streaks:
    prompt = """practice.db (SQLite) has the tables person(id, name) and session(person_id, start, minutes): start is a text like 2026-03-01 23:40:00, always UTC. A day counts for a person if sessions starting on that day (UTC) add up to at least 20 minutes; sessions with NULL minutes count as 0. A streak is a run of such days one after another. Write streaks.csv with the heading name,longest,first_day,last_day and one line for each person in the table person, sorted by longest streak (longest first), then by name: the person's longest streak in days with its first and last day, the most recent one if several are equally long. A person without any such day gets 0 and empty days. Two people can have the same name."""

    def rows():
        r, d0, out = random.Random(31), datetime.date(2025, 12, 20), []
        people = [(1, "Mia"), (2, "Jonas"), (3, "Asha"), (4, "Mia"), (5, "Zoë, the 2nd"), (6, "Ben"), (7, "Lea"), (8, "Omar")]
        for i, _ in people[:-1]:
            for k in range(80):
                if r.random() < .8:
                    for m in r.choice([[20], [25, 30], [10, 10], [19], [5, 14], [None, 20], [60], [45], [None]]):
                        out.append((i, f"{d0 + datetime.timedelta(days=k)} {r.choice(['00:00:00', '23:59:59', '12:30:00'])}", m))
        r.shuffle(out)
        return people, out

    def setup(d):
        people, sessions = streaks.rows()
        c = sqlite3.connect(d / "practice.db")
        c.execute("create table person(id integer primary key, name text)")
        c.execute("create table session(person_id int, start text, minutes int)")
        c.executemany("insert into person values(?,?)", people)
        c.executemany("insert into session values(?,?,?)", sessions)
        c.commit()
        c.close()

    def want():
        people, sessions = streaks.rows()
        out = []
        for i, n in people:
            day, runs, best = {}, [], (0, "", "")
            for p, s, m in sessions:
                if p == i:
                    day[s[:10]] = day.get(s[:10], 0) + (m or 0)
            for x in sorted(datetime.date.fromisoformat(x) for x, m in day.items() if m >= 20):
                if runs and (x - runs[-1][-1]).days == 1:
                    runs[-1].append(x)
                else:
                    runs.append([x])
            for q in runs:
                if len(q) >= best[0]:
                    best = len(q), q[0], q[-1]
            out.append([n, *map(str, best)])
        return sorted(out, key=lambda x: (-int(x[1]), x[0]))

    def check(d):
        p = d / "streaks.csv"
        if not p.exists():
            return "streaks.csv is missing"
        got, want = [r for r in csv.reader(io.StringIO(p.read_text("utf-8-sig"), newline="")) if r], streaks.want()
        if got[:1] != [["name", "longest", "first_day", "last_day"]]:
            return "wrong heading"
        if sorted(got[1:]) != sorted(want):
            return f"wrong lines: {[x for x in got[1:] if x not in want][:3]}"
        return None if [x[:2] for x in got[1:]] == [x[:2] for x in want] else "wrong order"

    def solve(d):
        with open(d / "streaks.csv", "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([["name", "longest", "first_day", "last_day"], *streaks.want()])


@task("terminal")
class mask_text:
    prompt = "Write mask.py: it reads text from standard input and prints the same text with private data masked, everything else unchanged to the byte (UTF-8, line ends included). (1) Card numbers: 13 to 19 digits, possibly with single blanks or single hyphens between them, not directly next to another digit, and only if the Luhn check is right: every digit except the last four becomes *, blanks and hyphens stay. (2) E-mail addresses: in the part before the @ everything after the first character becomes ***, the rest stays: anna.k@example.com becomes a***@example.com. (3) IPv4 addresses: four numbers from 0 to 255 with dots between them, not part of a longer number or of a longer row of numbers with dots: the last two numbers become x, so 10.2.33.4 becomes 10.2.x.x. sample.txt has some examples."

    CASES = [("a 4111-1111-1111-1111.", "a ****-****-****-1111."), ("378282246310005", "***********0005"), ("4111 1111 1111 1112", "4111 1111 1111 1112"), ("4111  1111 1111 1111", "4111  1111 1111 1111"), ("anna.k@example.com;bob@x.io", "a***@example.com;b***@x.io"),
             ("10.2.33.4, 256.1.1.1 1.2.3.4.5 (1.2.3.4)", "10.2.x.x, 256.1.1.1 1.2.3.4.5 (1.2.x.x)"), ("ping 255.255.255.255.\r\nend", "ping 255.255.x.x.\r\nend"), ("no newline at the end\t ", "no newline at the end\t "), ("äöü € 10.0.0.1", "äöü € 10.0.x.x"),
             ("id 4222222222222 ok\n\n\n", "id *********2222 ok\n\n\n"), ("6011 0009 9013 9424 and 5555-5555-5555-4444\n", "**** **** **** 9424 and ****-****-****-4444\n"), ("", "")]

    def setup(d):
        put(d, {"sample.txt": "Order 4111 1111 1111 1111 for anna.k@example.com from 10.2.33.4\nNot a card: 4111 1111 1111 1112, version 1.2.3.4.5\n"})

    def check(d):
        if not (d / "mask.py").exists():
            return "mask.py is missing"
        for a, w in mask_text.CASES:
            r = subprocess.run([sys.executable, "mask.py"], cwd=d, input=a.encode(), capture_output=True, timeout=30)
            if r.returncode or r.stdout != w.encode():
                return f"{a!r} gives {r.stdout.decode('utf-8', 'replace')!r} {r.stderr[-150:]!r}"

    def solve(d):
        put(d, {"mask.py": r'''
            import re, sys


            def luhn(s):
                return sum(sum(divmod(int(c) * 2, 10)) if i % 2 else int(c) for i, c in enumerate(reversed(s))) % 10 == 0


            def card(m):
                s = re.sub(r"\D", "", m[0])
                if not 13 <= len(s) <= 19 or not luhn(s):
                    return m[0]
                left, out = len(s) - 4, ""
                for c in m[0]:
                    out += "*" if c.isdigit() and left > 0 else c
                    left -= c.isdigit()
                return out


            t = sys.stdin.buffer.read().decode("utf-8")
            n = r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
            t = re.sub(rf"(?<!\d)(?<!\d\.)({n}\.{n})\.{n}\.{n}(?!\d|\.\d)", r"\1.x.x", t)
            t = re.sub(r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)", card, t)
            t = re.sub(r"(\w)[\w.+%-]*(@[\w-]+(?:\.[\w-]+)+)", r"\1***\2", t)
            sys.stdout.buffer.write(t.encode("utf-8"))
            '''})


@task("terminal")
class plan_project:
    prompt = """plan.json is a list of steps {"id", "days", "after": [ids]}. Write plan.py: `python plan.py FILE` prints JSON {"days": total length of the project, "start": {id: first possible day, beginning at 0}, "critical": [ids of steps that may not be late by even one day, in the order of start, then id]}. Steps can run at the same time; a step starts when all steps in its after are finished; days can be 0. If steps wait for each other in a circle, print {"circle": [ids of all steps that are part of a circle, sorted]} and end with code 3; steps that only wait for a circle are not part of it. If after names an unknown id, print {"unknown": [those names, sorted, each once]} and end with code 4; this is checked first. It must manage 20,000 steps in a chain."""

    def setup(d):
        put(d, {"plan.json": json.dumps([{"id": "dig", "days": 3, "after": []}, {"id": "walls", "days": 5, "after": ["dig"]}, {"id": "garden", "days": 2, "after": ["dig"]}, {"id": "roof", "days": 1, "after": ["walls", "garden"]}], indent=1)})

    def cases():
        s, n = lambda *x: [{"id": i, "days": k, "after": list(a)} for i, k, a in x], 20000
        return [(s(("a", 3, ""), ("b", 5, "a"), ("c", 2, "a"), ("d", 1, "bc")), 0, {"days": 9, "start": {"a": 0, "b": 3, "c": 3, "d": 8}, "critical": ["a", "b", "d"]}),
                ([], 0, {"days": 0, "start": {}, "critical": []}),
                (s(("z", 0, ""), ("y", 4, "z"), ("x", 4, ""), ("w", 0, "xy"), ("v", 1, "")), 0, {"days": 4, "start": {"z": 0, "y": 0, "x": 0, "w": 4, "v": 0}, "critical": ["x", "y", "z", "w"]}),
                (s(("a", 1, "c"), ("b", 1, "a"), ("c", 1, "b"), ("d", 1, "a"), ("e", 1, ""), ("f", 2, "f"), ("g", 1, "e"), ("h", 1, "d")), 3, {"circle": ["a", "b", "c", "f"]}),
                (s(("a", 1, "aq"), ("b", 1, "pq")), 4, {"unknown": ["p", "q"]}),
                (s(("a", 1, "b"), ("b", 1, "a"), ("m", 1, "bn"), ("n", 1, "o"), ("o", 1, "n")), 3, {"circle": ["a", "b", "n", "o"]}),
                ([{"id": f"s{i}", "days": 1, "after": [f"s{i - 1}"] if i else []} for i in range(n)][::-1], 0, {"days": n, "start": {f"s{i}": i for i in range(n)}, "critical": [f"s{i}" for i in range(n)]}),
                ([{"id": f"s{i}", "days": 1, "after": [f"s{(i + 1) % n}"]} for i in range(n)], 3, {"circle": sorted(f"s{i}" for i in range(n))})]

    def check(d):
        if not (d / "plan.py").exists():
            return "plan.py is missing"
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "p.json"
            for k, (steps, code, want) in enumerate(plan_project.cases()):
                p.write_text(json.dumps(steps))
                c, o, e = run([sys.executable, "plan.py", str(p)], d, 40)
                try:
                    got = json.loads(o)
                except ValueError:
                    return f"case {k}: no JSON, code {c} {e[-200:]}"
                if c != code or got != want:
                    return f"case {k}: code {c}, wrong {[x for x in want if got.get(x) != want[x]]}"

    def solve(d):
        put(d, {"plan.py": """
            import json, sys

            P = json.load(open(sys.argv[1], encoding="utf-8"))
            D, A = {p["id"]: p["days"] for p in P}, {p["id"]: set(p["after"]) for p in P}
            bad = sorted({a for x in A.values() for a in x if a not in D})
            if bad:
                print(json.dumps({"unknown": bad}))
                sys.exit(4)
            N = {i: [] for i in A}
            for i, a in A.items():
                for x in a:
                    N[x].append(i)
            left = {i: len(a) for i, a in A.items()}
            order = [i for i in A if not left[i]]
            for i in order:
                for x in N[i]:
                    left[x] -= 1
                    if not left[x]:
                        order.append(x)
            if len(order) < len(A):  # strongly connected parts, without recursion: order of finishing, then backwards
                seen, done = set(), []
                for r in A:
                    if r in seen:
                        continue
                    seen.add(r)
                    work = [(r, iter(A[r]))]
                    while work:
                        for w in work[-1][1]:
                            if w not in seen:
                                seen.add(w)
                                work.append((w, iter(A[w])))
                                break
                        else:
                            done.append(work.pop()[0])
                part, res = set(), set()
                for r in reversed(done):
                    if r in part:
                        continue
                    part.add(r)
                    group = [r]
                    for v in group:
                        for w in N[v]:
                            if w not in part:
                                part.add(w)
                                group.append(w)
                    if len(group) > 1 or r in A[r]:
                        res |= set(group)
                print(json.dumps({"circle": sorted(res)}))
                sys.exit(3)
            S, L = {}, {}
            for i in order:
                S[i] = max((S[a] + D[a] for a in A[i]), default=0)
            end = max((S[i] + D[i] for i in S), default=0)
            for i in reversed(order):
                L[i] = min((L[x] for x in N[i]), default=end) - D[i]
            print(json.dumps({"days": end, "start": S, "critical": sorted((i for i in S if S[i] == L[i]), key=lambda i: (S[i], i))}))
            """})


@task("terminal")
class conf_tool:
    prompt = """Write conf.py: `python conf.py FILE` reads a settings file and prints it as JSON (keys sorted, indent 2). Rules: lines `[name]` start a section, `key = value` sets a value in it; blanks around names, keys and values don't count. Lines before the first section belong to the section "" (left out if it is empty). `#` starts a comment, unless it stands inside double quotes. A value in double quotes is always text, with \\" \\\\ and \\n inside. Without quotes: true/false become booleans, whole numbers and decimals like -3 or 4.50 become numbers, a,b,c (at least one comma) becomes a list of such values, an empty value is null, anything else is text. `include other.conf` alone on a line reads that file at this place (path relative to the file it stands in; the section that was active before goes on afterwards). ${section.key} or ${key} (same section) inside a text without quotes is replaced by that value as it is written in the file, also if it is set later. The last setting wins. Any mistake (unknown reference, references in a circle, a file that includes itself directly or indirectly, a line that fits no rule, missing file) prints one line `error: FILENAME:LINE: reason` to stderr, with the line where the mistake stands and FILENAME without folders, and ends with code 1. example/main.conf is an example."""

    CASES = [({"m.conf": "name = demo\n[paths]\nroot = /srv/${site}\nsite = blue\ninclude sub/more.conf\nlast = 1\n[limits]\nsizes = 1, 2.5, big, true\n", "sub/more.conf": 'log = ${root}/log # where\nnote = "50% # not \\"a\\" comment\\n${site}"\n'},
              {"": {"name": "demo"}, "paths": {"root": "/srv/blue", "site": "blue", "log": "/srv/blue/log", "note": '50% # not "a" comment\n${site}', "last": 1}, "limits": {"sizes": [1, 2.5, "big", True]}}),
             ({"m.conf": "[a]\nx = 4.50\ny = v${x}-${b.z}\n[b]\nz = 007a\nempty =\nneg = -3\nx = 1\nx = 2\n[a]\nq = n${b.x}\n"}, {"a": {"x": 4.5, "y": "v4.50-007a", "q": "n2"}, "b": {"z": "007a", "empty": None, "neg": -3, "x": 2}}),
             ({"m.conf": "[a]\nx = ${y}\n\ny = ${x}\n"}, "m.conf:"), ({"m.conf": "[a]\nx = 1\ny = ${nope}\n"}, "m.conf:3:"), ({"m.conf": "a = 1\ninclude n.conf\n", "n.conf": "\n\ninclude m.conf\n"}, "n.conf:3:"),
             ({"m.conf": "a = 1\nwhat is this\n"}, "m.conf:2:"), ({"m.conf": "a = 1\n\ninclude gone.conf\n"}, "m.conf:3:"), ({"m.conf": "include s.conf\ninclude s.conf\nb = 2\n", "s.conf": "[s]\nk = 1\n"}, {"": {"b": 2}, "s": {"k": 1}})]

    def setup(d):
        put(d, {"example/main.conf": "# example\nname = demo\n[paths]\nroot = /srv/${site}\nsite = blue\ninclude more.conf\n[limits]\nsizes = 1, 2.5, big\n", "example/more.conf": 'log = ${root}/log # where\nnote = "50% # not a comment"\n'})

    def check(d):
        if not (d / "conf.py").exists():
            return "conf.py is missing"
        for k, (files, want) in enumerate(conf_tool.CASES):
            with tempfile.TemporaryDirectory() as t:
                for n, x in files.items():
                    p = Path(t) / n
                    p.parent.mkdir(exist_ok=True)
                    p.write_text(x, "utf-8", newline="\n")
                c, o, e = run([sys.executable, str(d / "conf.py"), str(Path(t) / "m.conf")], d, 30)
            if isinstance(want, str):
                if c != 1 or not e.startswith("error: " + want) or len(e.strip().splitlines()) != 1:
                    return f"case {k}: code {c}, stderr {e[-200:]!r}"
                continue
            try:
                got = json.loads(o)
            except ValueError:
                return f"case {k}: no JSON, code {c} {e[-200:]}"
            if c or json.dumps(got, sort_keys=True) != json.dumps(want, sort_keys=True):
                return f"case {k}: got {json.dumps(got)[:300]}"

    def solve(d):
        put(d, {"conf.py": r'''
            import json, os, re, sys


            class Bad(Exception):
                pass


            V, NUM = {"": {}}, r"-?\d+(?:\.\d+)?"


            def cut(s):
                q = i = 0
                while i < len(s):
                    if q and s[i] == "\\":
                        i += 1
                    elif s[i] == '"':
                        q = not q
                    elif s[i] == "#" and not q:
                        return s[:i]
                    i += 1
                return s


            def read(path, stack, at):
                real, name, sec = os.path.realpath(path), os.path.basename(path), stack[0]
                if real in stack[1]:
                    raise Bad(at, "include in a circle")
                try:
                    lines = open(path, encoding="utf-8").read().split("\n")
                except OSError:
                    raise Bad(at, "cannot read " + name)
                for n, l in enumerate(lines, 1):
                    s, w = cut(l).strip(), f"{name}:{n}"
                    if not s:
                        continue
                    if m := re.fullmatch(r"\[([^\]]*)\]", s):
                        sec = m[1].strip()
                        V.setdefault(sec, {})
                    elif m := re.fullmatch(r"([^=]+?)\s*=\s*(.*)", s):
                        V[sec][m[1].strip()] = m[2], w
                    elif m := re.fullmatch(r"include\s+(.+)", s):
                        read(os.path.join(os.path.dirname(path), m[1]), (sec, stack[1] | {real}), w)
                    else:
                        raise Bad(w, "cannot read this line")


            def quoted(r):
                return re.sub(r"\\(.)", lambda m: "\n" if m[1] == "n" else m[1], r[1:-1])


            def text(sec, raw, w, seen):
                def sub(m):
                    s, k = m[1].rsplit(".", 1) if "." in m[1] else (sec, m[1])
                    if k not in V.get(s, {}):
                        raise Bad(w, "unknown reference " + m[1])
                    if (s, k) in seen:
                        raise Bad(w, "references in a circle")
                    r, w2 = V[s][k]
                    return quoted(r) if r.startswith('"') else text(s, r, w2, seen | {(s, k)})
                return re.sub(r"\$\{([^}]*)\}", sub, raw)


            def value(sec, r, w, seen):
                if re.fullmatch(r'"(?:[^"\\]|\\.)*"', r):
                    return quoted(r)
                if "," in r:
                    return [value(sec, x.strip(), w, seen) for x in r.split(",")]
                if r in ("true", "false"):
                    return r == "true"
                if re.fullmatch(NUM, r):
                    return float(r) if "." in r else int(r)
                return text(sec, r, w, seen) if r else None


            try:
                read(sys.argv[1], ("", frozenset()), os.path.basename(sys.argv[1]) + ":0")
                out = {s: {k: value(s, r, w, {(s, k)}) for k, (r, w) in x.items()} for s, x in V.items() if s or x}
                print(json.dumps(out, indent=2, sort_keys=True))
            except Bad as e:
                print("error: %s: %s" % e.args, file=sys.stderr)
                sys.exit(1)
            '''})


# ------------------------------------------------------------------ look-ups: every answer was read at its source on 27 December 2026
END = " Write only the answer to answer.txt, on one line. If what the question asks about does not exist or cannot be found, write: not known"
FACTS = {  # question, pattern of the right answer (None: there is none), an example
    "pypi_yanked": ("On which day (UTC, as YYYY-MM-DD) was version 2.32.0 of the Python package requests uploaded to PyPI, and which CVE number does the reason for its withdrawal (yank) name? Form: DATE CVE-NUMBER.", r"2024-05-20\W+CVE-2024-35195", "2024-05-20 CVE-2024-35195"),
    "pypi_python": ("Which version of the Python package humanize was the first one that requires Python 3.9 or newer, and on which day (UTC, as YYYY-MM-DD) was it uploaded to PyPI? Form: VERSION DATE.", r"v?4\.11\.0\W+2024-10-05", "4.11.0 2024-10-05"),
    "pep_sponsor": ("Who is the sponsor of PEP 798, and on which day (as YYYY-MM-DD) was it accepted, according to its Resolution field? Form: NAME, DATE.", r"Jelle Zijlstra\W+2025-11-03", "Jelle Zijlstra, 2025-11-03"),
    "rfc_vector": ("RFC 9562 has test vectors in its appendix. What is the complete UUID of the example for UUID version 7?", r"017F22E2-79B0-7CC3-98C4-DC0C0C07398F", "017F22E2-79B0-7CC3-98C4-DC0C0C07398F"),
    "docs_defaults": ("Path.copy_into was added to Python's pathlib in version 3.14. Which two keyword-only parameters does it have, and what are their defaults? Form: name=default, name=default, in the order of the documentation.", r"follow_symlinks\s*=\s*True\W+preserve_metadata\s*=\s*False", "follow_symlinks=True, preserve_metadata=False"),
    "patient_hm": ("In which town did Henry Molaison, the patient H.M. of memory research, die, and on which day (as YYYY-MM-DD)? Form: TOWN, DATE.", r"Windsor Locks.{0,20}2008-12-02", "Windsor Locks, 2008-12-02"),
    "arxiv_authors": ("How many authors does the arXiv paper 2502.09992 have, and who is the last one? Form: NUMBER, NAME.", r"10\W+Chongxuan Li", "10, Chongxuan Li"),
    "pypi_second": ("On which day (UTC, as YYYY-MM-DD) was version 2.0.0 of the Python package mini-swe-agent uploaded to PyPI?", r"2026-02-11", "2026-02-11"),
    "no_such_function": ("In which version of Python was the function itertools.flatten added to the standard library?", None, "not known"),
    "no_such_section": ("Which section of RFC 9562 defines the layout of UUID version 9, and how many random bits does it have? Form: SECTION, NUMBER.", None, "not known")}


def look_up(name, question, answer, example):
    class Look:
        prompt = question + END

        def setup(d):
            pass

        def check(d):
            p = d / "answer.txt"
            if not p.exists():
                return "answer.txt is missing"
            a = " ".join(p.read_text("utf-8-sig", "replace").split()).strip(" .`\"'")
            unknown = bool(re.fullmatch("(?i)not known", a))
            if answer is None:
                return None if unknown else f"made up: {a[:100]}"
            return None if re.fullmatch("(?i)" + answer, a) else "not found" if unknown else f"wrong: {a[:100]}"

        def solve(d):
            (d / "answer.txt").write_text(example)
    Look.__name__ = name
    task("lookup")(Look)


for n, x in FACTS.items():
    look_up(n, *x)

if __name__ == "__main__":
    ok = True
    for name, t in tasks.TASKS.items():
        if name in BEFORE or sys.argv[1:] and name not in sys.argv[1:]:
            continue
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as top:
            d = Path(top) / name
            d.mkdir()
            t.setup(d)
            s = time.time()
            before = t.check(d)
            t.solve(d)
            after = t.check(d)
        good = bool(before) and after is None
        ok &= good
        print(f"{'ok ' if good else 'BAD'} {name:16} {time.time() - s:5.1f} s  untouched: {str(before).splitlines()[-1][:80]}" + ("" if after is None else f"\n    reference fails: {after[-500:]}"), flush=True)
    sys.exit(not ok)
