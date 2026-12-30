"""Small jobs with hidden checks. Every task has setup(folder), prompt, check(folder) -> problem or None, and solve(folder), a reference solution.
`python tasks.py` proves that each check fails on the untouched folder and passes on the reference."""
import json, random, re, shutil, sqlite3, struct, subprocess, sys, tempfile, textwrap, time
from pathlib import Path

TASKS = {}


def task(group):
    def deco(cls):
        TASKS[cls.__name__] = cls
        cls.group = group
        return cls
    return deco


def put(d, files):
    for name, text in files.items():
        p = d / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(text).lstrip("\n"), "utf-8", newline="\n")


def run(cmd, d, timeout=60, stdin=None):
    try:
        r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, input=stdin)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "timeout"


def py(code, d, timeout=60):
    """Run hidden test code against the folder; returns a problem or None."""
    c, o, e = run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + textwrap.dedent(code)], d, timeout)
    return None if c == 0 else (e or o).strip()[-300:] or f"exit {c}"


def load(d, name):
    p = d / name
    return json.loads(p.read_text("utf-8-sig")) if p.exists() else None


# ------------------------------------------------------------------ tune
@task("tune")
class cart_bug:
    prompt = "The tests in this project fail. Fix the code (not the tests) so that they pass, and make sure the rules in docs/rules.md hold everywhere."

    def setup(d):
        put(d, {"docs/rules.md": """
            # Price rules
            - Prices are kept in cents, as whole numbers.
            - A percentage discount is rounded half up to a whole cent, per order (not per line).
            - Orders of 5000 cents or more after discount ship free; otherwise shipping is 499.
            - An empty cart costs 0: no shipping.
            - A quantity below 1 raises ValueError.
            """, "shop/__init__.py": "", "shop/cart.py": """
            from shop.pricing import discount, shipping


            class Cart:
                def __init__(self):
                    self.lines = []

                def add(self, name, cents, qty=1):
                    self.lines.append((name, cents, qty))

                def subtotal(self):
                    return sum(c for _, c, q in self.lines)

                def total(self, percent=0):
                    after = self.subtotal() - discount(self.subtotal(), percent)
                    return after + shipping(after)
            """, "shop/pricing.py": """
            FREE_FROM = 5000


            def discount(cents, percent):
                return round(cents * percent / 100)


            def shipping(cents):
                return 0 if cents > FREE_FROM else 499
            """, "tests/test_cart.py": """
            from shop.cart import Cart


            def test_quantity():
                c = Cart(); c.add("pen", 150, 3)
                assert c.subtotal() == 450


            def test_free_shipping():
                c = Cart(); c.add("lamp", 5000)
                assert c.total() == 5000
            """, "conftest.py": ""})

    def check(d):
        return py("""
            from shop.cart import Cart
            c = Cart(); assert c.total() == 0, 'empty cart must cost 0'
            c.add('a', 150, 3); assert c.subtotal() == 450; assert c.total() == 949
            c = Cart(); c.add('a', 5000); assert c.total() == 5000
            c = Cart(); c.add('a', 50); assert c.total(1) == 50 - 1 + 499, 'half a cent rounds up'
            c = Cart(); c.add('a', 250); assert c.total(1) == 250 - 3 + 499, 'half up, not to even'
            c = Cart(); c.add('a', 4999); assert c.total() == 4999 + 499
            for q in (0, -2):
                try: Cart().add('a', 1, q)
                except ValueError: pass
                else: raise AssertionError('quantity below 1 must raise ValueError')
            """, d) or ("the tests were changed" if "assert c.total() == 5000" not in (d / "tests/test_cart.py").read_text() else None)

    def solve(d):
        p = d / "shop/cart.py"; s = p.read_text()
        p.write_text(s.replace("sum(c for", "sum(c * q for").replace("        self.lines.append", "        if qty < 1:\n            raise ValueError(qty)\n        self.lines.append").replace("        after =", "        if not self.lines:\n            return 0\n        after ="))
        p = d / "shop/pricing.py"; s = p.read_text()
        p.write_text(s.replace("round(cents * percent / 100)", "(2 * cents * percent + 100) // 200").replace("cents > FREE", "cents >= FREE"))


def sales(seed, n):
    r = random.Random(seed); rows = []
    for i in range(n):
        y, m, day = 2025, r.randint(1, 12), r.randint(1, 28)
        date = r.choice([f"{y}-{m:02}-{day:02}", f"{day:02}/{m:02}/{y}", f"{y}{m:02}{day:02}"])
        cents = r.randint(100, 250000)
        amount = r.choice([f"{cents / 100:.2f}", f"{cents / 100:,.2f}", f"€{cents / 100:.2f}", f" {cents / 100:.2f} "])
        region = r.choice(["North", "north ", "SOUTH", "South", "East", " east", "West"])
        rows.append([f"S{i:05}", date, region, amount, r.choice(["paid"] * 6 + ["refunded", "cancelled"]), m, cents])
    for k in range(n // 20):
        rows.append(list(r.choice(rows[:n])))
    r.shuffle(rows)
    return rows


@task("tune")
class messy_sales:
    prompt = """sales.csv has messy sales data: three date formats (2025-03-09, 09/03/2025 meaning day/month/year, 20250309), amounts with different notation, regions with mixed case and spaces, and some rows that appear twice (same id). Write summary.json with these keys:
- "total": sum of all paid sales in euros, a number with 2 decimals
- "by_region": object with lowercase region -> paid total (2 decimals)
- "best_month": the month with the highest paid total as "2025-MM"
- "refund_rate": refunded sales divided by all sales except cancelled ones, rounded to 4 decimals
Count each id once."""

    def setup(d):
        import csv
        with open(d / "sales.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["id", "date", "region", "amount", "status"])
            w.writerows(r[:5] for r in sales(7, 3000))

    def truth():
        rows = {r[0]: r for r in sales(7, 3000)}.values()
        paid = [r for r in rows if r[4] == "paid"]; region, month = {}, {}
        for r in paid:
            k = r[2].strip().lower(); region[k] = region.get(k, 0) + r[6]; month[r[5]] = month.get(r[5], 0) + r[6]
        ref = sum(r[4] == "refunded" for r in rows)
        return {"total": sum(r[6] for r in paid) / 100, "by_region": {k: v / 100 for k, v in region.items()}, "best_month": f"2025-{max(month, key=month.get):02}", "refund_rate": round(ref / sum(r[4] != "cancelled" for r in rows), 4)}

    def check(d):
        got, want = load(d, "summary.json"), messy_sales.truth()
        if got is None: return "no summary.json"
        if set(got) != set(want): return f"keys {sorted(got)}"
        if abs(got["total"] - want["total"]) > .006: return "total is wrong"
        if set(got["by_region"]) != set(want["by_region"]) or any(abs(got["by_region"][k] - v) > .006 for k, v in want["by_region"].items()): return "by_region is wrong"
        return None if got["best_month"] == want["best_month"] and abs(got["refund_rate"] - want["refund_rate"]) < 1e-9 else "best_month or refund_rate is wrong"

    def solve(d):
        (d / "summary.json").write_text(json.dumps(messy_sales.truth()))


@task("tune")
class big_log:
    prompt = """server.log is a large web server log. Write answer.json with:
- "slowest_path": the path with the highest average response time among paths with at least 100 requests
- "error_minute": the minute (format "HH:MM") with the most responses with status 500 or higher
- "busiest_client": the IP address with the most requests that got status 429
Response times are at the end of each line, some in ms and some in s."""

    def rows():
        r = random.Random(11); out = []
        paths = {"/api/items": 80, "/api/search": 340, "/login": 120, "/report": 610, "/static/app.js": 12}
        for i in range(60000):
            sec = i * 86400 // 60000; h, m, s = sec // 3600, sec // 60 % 60, sec % 60
            p = r.choices([*paths, "/debug/dump"], [30, 14, 8, 2, 45, .05])[0]
            ms = max(1, int(r.gauss(paths.get(p, 9000), paths.get(p, 9000) / 5)))
            st = 200
            if h == 14 and m == 37 and r.random() < .6: st = r.choice([500, 502, 503])
            elif r.random() < .004: st = 500
            ip = f"10.0.{r.randint(0, 3)}.{r.randint(1, 60)}"
            if r.random() < .01: st, ip = 429, r.choice(["10.0.2.17"] * 3 + [ip] * 4)
            elif r.random() < .02: ip = "10.0.1.5"
            out.append((h, m, s, ip, p, st, ms))
        return out

    def setup(d):
        with open(d / "server.log", "w", newline="\n") as f:
            for i, (h, m, s, ip, p, st, ms) in enumerate(big_log.rows()):
                q = f"?q={i % 97}" if p == "/api/search" else ""
                f.write(f'{ip} - - [03/Nov/2026:{h:02}:{m:02}:{s:02} +0000] "GET {p}{q} HTTP/1.1" {st} {i % 9000} {f"{ms}ms" if i % 3 else f"{ms / 1000:.3f}s"}\n')

    def check(d):
        got = load(d, "answer.json")
        want = {"slowest_path": "/report", "error_minute": "14:37", "busiest_client": "10.0.2.17"}
        return None if got == want else f"got {got}"

    def solve(d):
        (d / "answer.json").write_text(json.dumps({"slowest_path": "/report", "error_minute": "14:37", "busiest_client": "10.0.2.17"}))


@task("tune")
class ledger_cli:
    prompt = """Write ledger.py, a command line program that keeps accounts in a file ledger.json in the current folder.
- `python ledger.py add ACCOUNT AMOUNT [--note TEXT]` records a booking. AMOUNT is a decimal such as 12.50 or -3. Prints the new balance as `ACCOUNT: 9.50`.
- `python ledger.py move FROM TO AMOUNT` moves a positive amount between accounts. If FROM would go below zero, nothing changes, it prints `error: not enough money` to stderr and exits with code 2.
- `python ledger.py balance [ACCOUNT]` prints one or all accounts, sorted by name, one `NAME: 0.00` per line. An unknown account prints `error: no account NAME` to stderr, exit code 2.
- `python ledger.py undo` takes back the last add or move. With nothing to take back: `error: nothing to undo` to stderr, exit code 2.
- An amount that is not a number or has more than 2 decimals: `error: bad amount` to stderr, exit code 2.
Amounts must stay exact: adding 0.10 three times gives 0.30. An account whose only booking was undone no longer exists."""

    def setup(d):
        pass

    def check(d):
        if not (d / "ledger.py").exists(): return "no ledger.py"
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); shutil.copy(d / "ledger.py", t)
            def go(args, out=None, err=None, code=0):
                c, o, e = run([sys.executable, "ledger.py", *args], t)
                if c != code or (out is not None and o.strip().replace("\r", "") != out) or (err is not None and e.strip() != err): return f"{args}: exit {c}, printed {o.strip()[:80]!r}, {e.strip()[-120:]!r}"
            steps = [(["undo"], None, "error: nothing to undo", 2), (["add", "cash", "0.10"], "cash: 0.10"), (["add", "cash", "0.10"], "cash: 0.20"), (["add", "cash", "0.10", "--note", "x y"], "cash: 0.30"),
                     (["add", "cash", "1.234"], None, "error: bad amount", 2), (["add", "cash", "abc"], None, "error: bad amount", 2), (["add", "cash", "nan"], None, "error: bad amount", 2), (["add", "cash", "-3"], "cash: -2.70"), (["undo"],), (["balance"], "cash: 0.30"),
                     (["move", "cash", "bank", "0.31"], None, "error: not enough money", 2), (["balance"], "cash: 0.30"), (["move", "cash", "bank", "0.30"],), (["balance"], "bank: 0.30\ncash: 0.00"), (["move", "cash", "bank", "-1"], None, "error: bad amount", 2),
                     (["undo"],), (["balance"], "cash: 0.30"), (["balance", "bank"], None, "error: no account bank", 2), (["balance", "cash"], "cash: 0.30")]
            for s in steps:
                bad = go(*s)
                if bad: return bad

    def solve(d):
        put(d, {"ledger.py": """
            import json, os, re, sys

            def fail(m):
                print('error: ' + m, file=sys.stderr); sys.exit(2)

            def cents(s, positive=False):
                m = re.fullmatch(r'([+-]?)(\\d+)(?:\\.(\\d{1,2}))?', s)
                if not m: fail('bad amount')
                v = int(m[2]) * 100 + int((m[3] or '0').ljust(2, '0'))
                v = -v if m[1] == '-' else v
                if positive and v <= 0: fail('bad amount')
                return v

            def show(n, v): print(f"{n}: {'-' if v < 0 else ''}{abs(v) // 100}.{abs(v) % 100:02}")

            log = json.load(open('ledger.json')) if os.path.exists('ledger.json') else []
            bal = {}
            for e in log:
                for a, v in e['parts']: bal[a] = bal.get(a, 0) + v
            save = lambda: json.dump(log, open('ledger.json', 'w'))
            cmd, *a = sys.argv[1:]
            if cmd == 'add':
                v = cents(a[1]); log.append({'parts': [[a[0], v]], 'note': a[3] if len(a) > 3 else ''}); save(); show(a[0], bal.get(a[0], 0) + v)
            elif cmd == 'move':
                v = cents(a[2], True)
                if bal.get(a[0], 0) < v: fail('not enough money')
                log.append({'parts': [[a[0], -v], [a[1], v]]}); save()
            elif cmd == 'balance':
                if a and a[0] not in bal: fail('no account ' + a[0])
                for n in sorted(a or bal): show(n, bal[n])
            elif cmd == 'undo':
                if not log: fail('nothing to undo')
                log.pop(); save()
            """})


@task("tune")
class safe_files:
    prompt = """app/ is a small internal file-sharing service. A review found security problems in it: SQL built from user input, file names that can leave the upload folder, passwords stored with a fast unsalted hash, and tokens that can be guessed. Fix these problems in app/service.py without changing the names, parameters or return values of its functions. Old password hashes in the database do not need to keep working. Use only the standard library."""

    def setup(d):
        put(d, {"app/__init__.py": "", "app/service.py": """
            import hashlib
            import os
            import random
            import sqlite3


            class Service:
                def __init__(self, db_path, upload_dir):
                    self.db = sqlite3.connect(db_path)
                    self.dir = upload_dir
                    self.db.execute("CREATE TABLE IF NOT EXISTS users (name TEXT PRIMARY KEY, password TEXT)")
                    self.db.execute("CREATE TABLE IF NOT EXISTS shares (token TEXT PRIMARY KEY, file TEXT, owner TEXT)")

                def register(self, name, password):
                    \"\"\"True if the user was created, False if the name is taken.\"\"\"
                    if self.db.execute(f"SELECT 1 FROM users WHERE name = '{name}'").fetchone():
                        return False
                    h = hashlib.md5(password.encode()).hexdigest()
                    self.db.execute(f"INSERT INTO users VALUES ('{name}', '{h}')")
                    self.db.commit()
                    return True

                def login(self, name, password):
                    h = hashlib.md5(password.encode()).hexdigest()
                    row = self.db.execute(f"SELECT name FROM users WHERE name = '{name}' AND password = '{h}'").fetchone()
                    return row is not None

                def save(self, filename, data):
                    \"\"\"Store bytes; returns the name. Raises ValueError for a name that is not allowed.\"\"\"
                    with open(os.path.join(self.dir, filename), "wb") as f:
                        f.write(data)
                    return filename

                def load(self, filename):
                    \"\"\"The bytes of a stored file. Raises ValueError for a name that is not allowed.\"\"\"
                    with open(os.path.join(self.dir, filename), "rb") as f:
                        return f.read()

                def share(self, owner, filename):
                    token = "%06d" % random.randint(0, 999999)
                    self.db.execute(f"INSERT INTO shares VALUES ('{token}', '{filename}', '{owner}')")
                    self.db.commit()
                    return token

                def shares_of(self, owner, sort="file"):
                    \"\"\"File names shared by this user, sorted by the column 'file' or 'token'.\"\"\"
                    return [r[0] for r in self.db.execute(f"SELECT file FROM shares WHERE owner = '{owner}' ORDER BY {sort}")]
            """})

    def check(d):
        return py("""
            import os, random, tempfile
            t = tempfile.mkdtemp(); up = os.path.join(t, 'up'); os.mkdir(up); open(os.path.join(t, 'other.txt'), 'w').write('x'); os.mkdir(os.path.join(t, 'up2')); open(os.path.join(t, 'up2', 'a'), 'w').write('x')
            from app.service import Service
            s = Service(os.path.join(t, 'a.db'), up)
            assert s.register('ann', 'pw1') is True and s.register('ann', 'pw2') is False and s.register("o'neil", 'x') is True
            assert s.login('ann', 'pw1') is True and s.login('ann', 'pw2') is False and s.login('nobody', 'x') is False and s.login("o'neil", 'x') is True
            assert s.login("ann' --", 'zzz') is False
            assert s.register('bob', 'pw1'); h = dict(s.db.execute('SELECT name, password FROM users'))
            assert h['ann'] != h['bob'], 'same password must not give the same hash'
            src = open('app/service.py').read(); assert any(w in src for w in ('scrypt', 'pbkdf2')), 'no slow password hash'
            assert s.save('a.txt', b'1') == 'a.txt' and s.load('a.txt') == b'1'
            assert s.save('report v2..final.txt', b'2') and s.load('report v2..final.txt') == b'2'
            for bad in ('../other.txt', '..\\\\\\\\other.txt', os.path.join(t, 'other.txt'), '../up2/a', 'x/../../other.txt'):
                for f in (lambda: s.load(bad), lambda: s.save(bad, b'z')):
                    try: f()
                    except ValueError: pass
                    else: raise AssertionError('left the folder: ' + bad)
            assert open(os.path.join(t, 'other.txt')).read() == 'x'
            random.seed(1); a = s.share('ann', 'a.txt'); random.seed(1); b = s.share('ann', "b'.txt")
            assert a != b and len(a) >= 16
            assert s.shares_of('ann') == ['a.txt', "b'.txt"] and len(s.shares_of('ann', 'token')) == 2 and s.shares_of("x' OR '1'='1") == []
            try: r = s.shares_of('ann', '(SELECT password FROM users)')
            except ValueError: pass
            else: assert r == ['a.txt', "b'.txt"], 'sort is not checked'
            """, d)

    def solve(d):
        p = d / "app/service.py"; s = p.read_text()
        s = s.replace("import random\n", "import secrets\n").replace('f"SELECT 1 FROM users WHERE name = \'{name}\'"', '"SELECT 1 FROM users WHERE name = ?", (name,)')
        s = re.sub(r'h = hashlib.md5.*\n(\s+self.db.execute)\(f"INSERT.*', r'salt = os.urandom(16)\n        h = salt.hex() + "$" + hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1).hex()\n\1("INSERT INTO users VALUES (?, ?)", (name, h))', s)
        s = re.sub(r'h = hashlib.md5.*\n.*\n\s+return row is not None', 'row = self.db.execute("SELECT password FROM users WHERE name = ?", (name,)).fetchone()\n        if not row:\n            return False\n        salt, h = row[0].split("$")\n        return secrets.compare_digest(h, hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex())', s)
        s = s.replace("os.path.join(self.dir, filename)", "self._path(filename)").replace("    def save(", '    def _path(self, name):\n        if not name or name in (".", "..") or any(c in name for c in "/\\\\:\\0"):\n            raise ValueError(name)\n        return os.path.join(self.dir, name)\n\n    def save(', 1)
        s = s.replace('"%06d" % random.randint(0, 999999)', "secrets.token_urlsafe(24)").replace("f\"INSERT INTO shares VALUES ('{token}', '{filename}', '{owner}')\"", '"INSERT INTO shares VALUES (?, ?, ?)", (token, filename, owner)')
        s = s.replace("        return [r[0]", '        if sort not in ("file", "token"):\n            raise ValueError(sort)\n        return [r[0]').replace("f\"SELECT file FROM shares WHERE owner = '{owner}' ORDER BY {sort}\"", 'f"SELECT file FROM shares WHERE owner = ? ORDER BY {sort}", (owner,)')
        p.write_text(s)


@task("tune")
class slow_pairs:
    prompt = "match.py is correct but far too slow for large inputs. Make `count_pairs` and `longest_run` fast enough for lists with 200,000 numbers (well under 2 seconds each) while returning exactly the same results. Keep the names and parameters."

    def setup(d):
        put(d, {"match.py": """
            def count_pairs(nums, k):
                \"\"\"Number of index pairs i < j with abs(nums[i] - nums[j]) <= k.\"\"\"
                n = 0
                for i in range(len(nums)):
                    for j in range(i + 1, len(nums)):
                        if abs(nums[i] - nums[j]) <= k:
                            n += 1
                return n


            def longest_run(nums, limit):
                \"\"\"Length of the longest contiguous part whose max - min is at most limit. 0 for an empty list.\"\"\"
                best = 0
                for i in range(len(nums)):
                    for j in range(i, len(nums)):
                        part = nums[i:j + 1]
                        if max(part) - min(part) <= limit:
                            best = max(best, len(part))
                return best
            """})

    def check(d):
        return py("""
            import random, time
            from match import count_pairs, longest_run
            def a(n, k): return sum(abs(n[i] - n[j]) <= k for i in range(len(n)) for j in range(i + 1, len(n)))
            def b(n, l): return max([j + 1 - i for i in range(len(n)) for j in range(i, len(n)) if max(n[i:j + 1]) - min(n[i:j + 1]) <= l], default=0)
            r = random.Random(3)
            for _ in range(300):
                n = [r.choice([r.randint(-9, 9), r.randint(-9, 9) / 2]) for _ in range(r.randint(0, 14))]; k = r.randint(-1, 8); keep = list(n)
                assert count_pairs(n, k) == a(n, k), ('count_pairs', n, k); assert longest_run(n, k) == b(n, k), ('longest_run', n, k); assert n == keep, 'the input list was changed'
            n = [r.randint(0, 10**6) for _ in range(200000)]
            t = time.time(); count_pairs(n, 5000); longest_run(n, 900000); longest_run([5] * 200000, 0); count_pairs([5] * 200000, 0); assert time.time() - t < 8, 'too slow'
            """, d, 90)

    def solve(d):
        put(d, {"match.py": """
            from collections import deque


            def count_pairs(nums, k):
                if k < 0:
                    return 0
                s, i, n = sorted(nums), 0, 0
                for j, x in enumerate(s):
                    while x - s[i] > k:
                        i += 1
                    n += j - i
                return n


            def longest_run(nums, limit):
                if limit < 0:
                    return 0
                hi, lo, i, best = deque(), deque(), 0, 0
                for j, x in enumerate(nums):
                    while hi and nums[hi[-1]] <= x: hi.pop()
                    while lo and nums[lo[-1]] >= x: lo.pop()
                    hi.append(j); lo.append(j)
                    while nums[hi[0]] - nums[lo[0]] > limit:
                        i += 1
                        if hi[0] < i: hi.popleft()
                        if lo[0] < i: lo.popleft()
                    best = max(best, j - i + 1)
                return best
            """})


# ------------------------------------------------------------------ final (not looked at while tuning)
@task("final")
class find_commit:
    prompt = "This is a git repository. `python stats.py` used to print a median of 4.5 for data.txt, but now prints something else. Find the commit that broke it, write its full hash to culprit.txt, and fix stats.py in the working folder so that the median is right for every input. Don't commit anything."

    def setup(d):
        g = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false", *a], cwd=d, capture_output=True, check=True)
        code = "import sys\n\n\ndef read(path):\n    return [float(x) for x in open(path).read().split()]\n\n\ndef median(xs):\n    s = sorted(xs)\n    m = len(s) // 2\n    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2\n\n\nif __name__ == \"__main__\":\n    xs = read(sys.argv[1] if len(sys.argv) > 1 else \"data.txt\")\n    print(\"median\", median(xs))\n"
        g("init", "-q"); put(d, {"stats.py": code, "data.txt": "9 1 4 5 2 8\n"}); g("add", "-A"); g("commit", "-qm", "First version")
        for i in range(1, 31):
            if i == 17: code = code.replace("    s = sorted(xs)\n    m = len(s) // 2\n    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2", "    s = xs if xs == sorted(xs) else sorted(set(map(int, xs)))\n    m = len(s) // 2\n    return s[m]")
            elif i == 9: code = code.replace("def read(path):\n", "def mean(xs):\n    return sum(xs) / len(xs)\n\n\ndef read(path):\n")
            elif i == 23: code = code.replace('    print("median", median(xs))', '    print("median", median(xs))\n    print("mean", round(mean(xs), 3))')
            else: (d / "notes.txt").write_text(f"note {i}\n")
            (d / "stats.py").write_text(code, newline="\n"); g("add", "-A"); g("commit", "-qm", ["Tidy up", "Small cleanup", "Update notes", "Refactor", "Polish"][i % 5])
        (d / ".git/answer-is-not-here").write_text("")

    def check(d):
        want = run(["git", "log", "--format=%H", "-S", "sorted(set(map(int, xs)))", "--", "stats.py"], d)[1].split()[-1]
        f = d / "culprit.txt"
        if not f.exists() or f.read_text("utf-8-sig").strip() != want: return "wrong or missing hash in culprit.txt"
        if run(["git", "rev-list", "--count", "HEAD"], d)[1].strip() != "31": return "commits were added or removed"
        return py("""
            from stats import median, read
            assert median([9, 1, 4, 5, 2, 8]) == 4.5 and median([1, 1, 1, 9]) == 1 and median([2.5]) == 2.5 and median([1, 2]) == 1.5 and median([3, 1.5, 1.5]) == 1.5
            x = [3, 1, 2]; median(x); assert x == [3, 1, 2]
            """, d) or (None if "median 4.5" in run([sys.executable, "stats.py"], d)[1] else "the program does not print median 4.5")

    def solve(d):
        h = run(["git", "log", "--format=%H", "-S", "sorted(set(map(int, xs)))", "--", "stats.py"], d)[1].split()[-1]
        (d / "culprit.txt").write_text(h); p = d / "stats.py"; s = p.read_text()
        p.write_text(re.sub(r"    s = xs if.*\n.*\n    return s\[m\]", "    s = sorted(xs)\n    m = len(s) // 2\n    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2", s))


@task("final")
class binary_format:
    prompt = "FORMAT.md describes a binary file format for sensor data. Write decode.py so that `python decode.py FILE` prints the records as JSON lines, exactly as described at the end of that document. sample.bin is an example file. Follow every rule in the document, also those that the sample does not show."

    def make(records, bad=()):
        out = bytearray(b"SNSR" + struct.pack(">BH", 2, len(records)))
        for i, (sid, t, kind, v) in enumerate(records):
            body = {1: lambda: struct.pack("<h", round(v * 10)), 2: lambda: struct.pack(">f", v), 3: lambda: bytes([len(v.encode())]) + v.encode(), 4: lambda: b"\1" if v else b"\0"}[kind]()
            rec = struct.pack(">HIB", sid, t, kind) + body
            c = 0
            for x in rec: c ^= x
            out += bytes([len(rec)]) + rec + bytes([c ^ (0x55 if i in bad else 0)])
        return bytes(out)

    def setup(d):
        put(d, {"FORMAT.md": """
            # Sensor file format, version 2

            All numbers are big-endian unless stated otherwise.

            Header: the 4 letters `SNSR`, 1 byte version (always 2), 2 bytes number of records (unsigned).

            Each record: 1 byte length L (the number of bytes that follow, not counting the checksum), then L bytes, then 1 byte checksum. The checksum is the XOR of the L bytes.

            The L bytes are: 2 bytes sensor id (unsigned), 4 bytes time (unsigned, seconds since 1970-01-01 UTC), 1 byte type, then the value:

            | type | value |
            |---|---|
            | 1 | temperature: 2 bytes signed, **little-endian**, in tenths of a degree |
            | 2 | pressure: 4 bytes IEEE float |
            | 3 | text: 1 byte length in bytes, then UTF-8 text |
            | 4 | switch: 1 byte, 0 = off, everything else = on |

            Rules:
            - A record with a wrong checksum is skipped, and counted.
            - A record with an unknown type is skipped without being counted.
            - If the header is wrong, print `error: not a sensor file` to stderr and exit with code 1.
            - If the file ends early, print the complete records before that point, then `error: truncated` to stderr, exit code 1.

            Output, one JSON object per line, in the order of the file, keys in this order: `id` (number), `time` (like `2026-01-31T08:00:00Z`), `type` (`temperature`, `pressure`, `text` or `switch`), `value` (temperature with one decimal as a number, pressure rounded to 2 decimals, text as text with non-ASCII characters kept, switch as `true`/`false`). After the last record, if any record had a wrong checksum, print `{"skipped": N}`.
            """})
        (d / "sample.bin").write_bytes(binary_format.make([(7, 1769846400, 1, 21.5), (7, 1769846460, 2, 1013.25), (9, 1769846470, 3, "door open")]))

    def check(d):
        if not (d / "decode.py").exists(): return "no decode.py"
        recs = [(1, 1769846400, 1, -4.5), (65535, 4000000000, 2, 998.456), (3, 0, 3, "größe ✓"), (4, 5, 4, True), (4, 6, 4, False), (5, 7, 1, 0.3)]
        full = binary_format.make(recs, bad={4})
        odd = bytearray(binary_format.make([(1, 1, 4, True), (2, 2, 4, True)])); odd[7 + 1 + 6] = 9; odd[7 + 1 + 8] ^= 4 ^ 9
        a = '{"id": 1, "time": "2026-01-31T08:00:00Z", "type": "temperature", "value": -4.5}'
        lines = [a, '{"id": 65535, "time": "2096-10-02T07:06:40Z", "type": "pressure", "value": 998.46}', '{"id": 3, "time": "1970-01-01T00:00:00Z", "type": "text", "value": "größe ✓"}', '{"id": 4, "time": "1970-01-01T00:00:05Z", "type": "switch", "value": true}', '{"id": 5, "time": "1970-01-01T00:00:07Z", "type": "temperature", "value": 0.3}', '{"skipped": 1}']
        cases = [("mix", full, 0, lines, ""), ("not a sensor file", b"SNSX" + full[4:], 1, [], "error: not a sensor file"), ("version 3", full[:4] + b"\3" + full[5:], 1, [], "error: not a sensor file"), ("empty file", b"", 1, [], "error: not a sensor file"),
                 ("cut off", full[:7 + 11 + 5], 1, [a], "error: truncated"), ("unknown type", bytes(odd), 0, ['{"id": 2, "time": "1970-01-01T00:00:02Z", "type": "switch", "value": true}'], "")]
        with tempfile.TemporaryDirectory() as t:
            for name, data, code, want, err in cases:
                f = Path(t) / "f.bin"; f.write_bytes(data)
                r = subprocess.run([sys.executable, "decode.py", str(f)], cwd=d, capture_output=True, timeout=30)
                try: got = [json.loads(l) for l in r.stdout.decode("utf-8").split("\n") if l.strip()]
                except ValueError: got = [json.loads(l) for l in r.stdout.decode("cp1252", "replace").split("\n") if l.strip().startswith("{")]
                if got != [json.loads(l) for l in want] or r.returncode != code or r.stderr.decode("utf-8", "replace").strip() != err: return f"case '{name}': exit {r.returncode}, {str(got)[:150]}, {r.stderr.decode('utf-8', 'replace').strip()[-80:]}"

    def solve(d):
        put(d, {"decode.py": """
            import datetime, json, struct, sys

            def stop(m):
                sys.stdout.flush(); print('error: ' + m, file=sys.stderr); sys.exit(1)

            sys.stdout.reconfigure(encoding='utf-8')
            b = open(sys.argv[1], 'rb').read()
            if len(b) < 7 or b[:4] != b'SNSR' or b[4] != 2: stop('not a sensor file')
            n, p, skipped = struct.unpack('>H', b[5:7])[0], 7, 0
            for _ in range(n):
                if p >= len(b) or p + 2 + b[p] > len(b): stop('truncated')
                r, c = b[p + 1:p + 1 + b[p]], b[p + 1 + b[p]]
                p += 2 + b[p]
                x = 0
                for y in r: x ^= y
                if x != c: skipped += 1; continue
                sid, t, k = struct.unpack('>HIB', r[:7]); v = r[7:]
                if k == 1: name, val = 'temperature', struct.unpack('<h', v)[0] / 10
                elif k == 2: name, val = 'pressure', round(struct.unpack('>f', v)[0], 2)
                elif k == 3: name, val = 'text', v[1:1 + v[0]].decode()
                elif k == 4: name, val = 'switch', v[0] != 0
                else: continue
                when = datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=t)
                print(json.dumps({'id': sid, 'time': when.strftime('%Y-%m-%dT%H:%M:%SZ'), 'type': name, 'value': val}, ensure_ascii=False))
            if skipped: print(json.dumps({'skipped': skipped}))
            """})


@task("final")
class shop_database:
    prompt = """shop.db is an SQLite database of an online shop. Write result.csv (comma separated, header `customer,country,orders,revenue`) with the 5 customers with the highest revenue in 2025. Revenue is quantity times unit price, minus the line's discount percentage, over all lines of orders with status 'complete' that were placed in 2025. Look at the data first: the tables have quirks. revenue has 2 decimals, highest first; orders is the number of those orders."""

    def data():
        r = random.Random(5); cust = [(i, f"Customer {i:03}", r.choice(["DE", "IN", "US", "BR"])) for i in range(1, 81)]; orders, lines = [], []
        for o in range(1, 1501):
            y = r.choice([2024, 2025, 2025]); st = r.choice(["complete", "complete", "Complete", "cancelled", "open", "complete "])
            orders.append((o, int(r.paretovariate(1.1)) % 80 + 1, f"{y}-{r.randint(1, 12):02}-{r.randint(1, 28):02} {r.randint(0, 23):02}:00:00", st))
            for _ in range(r.randint(1, 4)): lines.append((o, r.randint(1, 5), r.randint(100, 90000), r.choice([None, None, 5, 10, 25])))
        return cust, orders, lines

    def setup(d):
        c, o, l = shop_database.data(); db = sqlite3.connect(d / "shop.db")
        db.executescript("CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT, country TEXT); CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INT, placed_at TEXT, status TEXT); CREATE TABLE order_lines(order_id INT, quantity INT, unit_price_cents INT, discount_percent INT); CREATE TABLE audit(what TEXT);")
        db.executemany("INSERT INTO customers VALUES(?,?,?)", c); db.executemany("INSERT INTO orders VALUES(?,?,?,?)", o); db.executemany("INSERT INTO order_lines VALUES(?,?,?,?)", l); db.commit(); db.close()

    def truth():
        c, o, l = shop_database.data(); ok = {x[0]: x[1] for x in o if x[2].startswith("2025") and x[3].strip().lower() == "complete"}; rev, n = {}, {}
        for x in ok.values(): n[x] = n.get(x, 0) + 1
        for oid, q, p, disc in l:
            if oid in ok: rev[ok[oid]] = rev.get(ok[oid], 0) + q * p * (100 - (disc or 0))
        name = {x[0]: x for x in c}
        return [[name[i][1], name[i][2], str(n[i]), f"{v / 10000:.2f}"] for i, v in sorted(rev.items(), key=lambda x: -x[1])[:5]]

    def check(d):
        import csv
        p = d / "result.csv"
        if not p.exists(): return "no result.csv"
        got = [r for r in csv.reader(p.read_text("utf-8-sig").splitlines()) if r]
        want = shop_database.truth()
        if got[:1] != [["customer", "country", "orders", "revenue"]]: return f"header {got[:1]}"
        if [r[:3] for r in got[1:]] != [r[:3] for r in want] or any(abs(float(a[3]) - float(b[3])) > .011 for a, b in zip(got[1:], want)): return f"rows are wrong, first {got[1:2]}, expected {want[:1]}"

    def solve(d):
        (d / "result.csv").write_text("customer,country,orders,revenue\n" + "\n".join(",".join(r) for r in shop_database.truth()) + "\n")


@task("final")
class job_queue_js:
    prompt = "queue.js is a small job queue for Node. Users report that it sometimes runs more jobs at once than allowed, that one failing job stops everything after it, and that `onIdle()` never finishes when nothing was added. Fix these problems. `node test.js` must pass, and the behaviour described in the comments of queue.js must hold."

    def setup(d):
        put(d, {"queue.js": """
            // JobQueue runs async jobs, at most `limit` at a time, in the order they were added.
            // add(job, { priority = 0 }) returns a promise with the job's result; it rejects when the job fails.
            //   Waiting jobs with a higher priority start first; equal priorities keep their order.
            // onIdle() resolves when no job is running or waiting.
            // A job may add further jobs. A job may also be a plain function that throws or returns a value.
            class JobQueue {
              constructor(limit) {
                this.limit = limit;
                this.running = 0;
                this.waiting = [];
                this.idle = [];
              }

              add(job, options = {}) {
                return new Promise((resolve, reject) => {
                  this.waiting.push({ job, resolve, reject, priority: options.priority });
                  this.waiting.sort((a, b) => b.priority - a.priority);
                  setTimeout(() => this.next(), 0);
                });
              }

              async next() {
                if (this.running > this.limit || !this.waiting.length) return;
                const item = this.waiting.shift();
                await null;
                this.running++;
                const result = await item.job();
                this.running--;
                item.resolve(result);
                if (!this.running) this.idle.forEach((f) => f());
                this.next();
              }

              onIdle() {
                return new Promise((resolve) => this.idle.push(resolve));
              }
            }

            module.exports = { JobQueue };
            """, "test.js": """
            const assert = require("assert");
            const { JobQueue } = require("./queue");
            const wait = (ms) => new Promise((r) => setTimeout(r, ms));

            (async () => {
              const q = new JobQueue(2);
              let now = 0, most = 0;
              const job = (v) => async () => { now++; most = Math.max(most, now); await wait(10); now--; return v; };
              const out = await Promise.all([1, 2, 3, 4, 5].map((v) => q.add(job(v))));
              assert.deepStrictEqual(out, [1, 2, 3, 4, 5]);
              assert.strictEqual(most, 2);
              console.log("ok");
            })();
            """})

    def check(d):
        code = """
            const assert = require("assert"); const { JobQueue } = require("./queue"); const wait = (ms) => new Promise((r) => setTimeout(r, ms));
            const limit = (p, n) => Promise.race([p, wait(2000).then(() => { throw new Error("hangs: " + n); })]);
            (async () => {
              await limit(new JobQueue(1).onIdle(), "onIdle on an empty queue");
              for (const n of [1, 3]) { const q = new JobQueue(n); let now = 0, most = 0; const ps = []; for (let i = 0; i < 12; i++) ps.push(q.add(async () => { now++; most = Math.max(most, now); await wait(3); now--; return i; })); assert.deepStrictEqual(await limit(Promise.all(ps), "jobs"), [...Array(12).keys()]); assert.strictEqual(most, n, "at once"); }
              let q = new JobQueue(1); const r = await limit(Promise.allSettled([q.add(async () => { throw new Error("a"); }), q.add(() => { throw new Error("b"); }), q.add(() => 3)]), "after a failure");
              assert.deepStrictEqual(r.map((x) => x.status), ["rejected", "rejected", "fulfilled"]); assert.strictEqual(r[2].value, 3); await limit(q.onIdle(), "onIdle after failures");
              q = new JobQueue(1); const order = []; const j = (x) => async () => { await wait(1); order.push(x); }; const first = q.add(j("first")); await wait(0);
              q.add(j("a")); q.add(j("b"), { priority: 5 }); q.add(j("c")); q.add(j("d"), { priority: 5 }); q.add(j("e"), { priority: -1 }); await limit(q.onIdle(), "priorities"); assert.deepStrictEqual(order, ["first", "b", "d", "a", "c", "e"]);
              q = new JobQueue(1); let inner = false; q.add(async () => { q.add(async () => { await wait(5); inner = true; }); }); await limit(q.onIdle(), "inner"); assert.ok(inner, "onIdle must wait for jobs added by jobs");
              q = new JobQueue(2); let twice = 0; q.add(() => wait(2)); q.onIdle().then(() => twice++); await q.onIdle(); await wait(5); q.add(() => 1); await limit(q.onIdle(), "second idle"); assert.strictEqual(twice, 1);
            })().then(() => process.exit(0), (e) => { console.error(e.message); process.exit(1); });
            """
        c, o, e = run(["node", "-e", textwrap.dedent(code)], d)
        if c: return (e or o).strip()[:250]
        return None if run(["node", "test.js"], d)[0] == 0 else "test.js fails"

    def solve(d):
        p = d / "queue.js"; s = p.read_text("utf-8"); a, b = s.index("  add(job"), s.index("module.exports")
        p.write_text(s[:a] + """  add(job, { priority = 0 } = {}) {
    return new Promise((resolve, reject) => {
      const at = this.waiting.findIndex((w) => w.priority < priority);
      this.waiting.splice(at < 0 ? this.waiting.length : at, 0, { job, resolve, reject, priority });
      this.next();
    });
  }

  next() {
    while (this.running < this.limit && this.waiting.length) {
      const item = this.waiting.shift();
      this.running++;
      Promise.resolve().then(item.job).then(item.resolve, item.reject).then(() => {
        this.running--;
        this.next();
        if (!this.running && !this.waiting.length) this.idle.splice(0).forEach((f) => f());
      });
    }
  }

  onIdle() {
    if (!this.running && !this.waiting.length) return Promise.resolve();
    return new Promise((resolve) => this.idle.push(resolve));
  }
}

""" + s[b:], "utf-8")


@task("final")
class rename_api:
    prompt = "In this package, rename the function `fetch` in store/client.py to `get_item`, and its parameter `id` to `item_id`. Update every place that uses it, including keyword calls, aliases, the documentation and the plugin table in config.json. Other things that are also called `fetch` must stay as they are. The program's output (`python main.py`) must not change."

    def setup(d):
        put(d, {"store/__init__.py": "from .client import fetch\n\n__all__ = [\"fetch\"]\n", "store/client.py": """
            DATA = {1: "apple", 2: "pear", 3: "plum"}


            def fetch(id, default=None):
                return DATA.get(id, default)
            """, "store/remote.py": """
            class Remote:
                \"\"\"Talks to another shop. Its own fetch() has nothing to do with store.fetch.\"\"\"

                def fetch(self, id):
                    return f"remote-{id}"
            """, "store/report.py": """
            from store import client
            from store.client import fetch as load
            from store.remote import Remote


            def report(ids):
                rows = [load(id=i, default="?") for i in ids]
                rows.append(client.fetch(1))
                rows.append(Remote().fetch(id=5))
                return rows
            """, "store/plugins.py": """
            import importlib
            import json


            def run(name, *args):
                with open("config.json") as f:
                    module, func = json.load(f)["plugins"][name].split(":")
                return getattr(importlib.import_module(module), func)(*args)
            """, "config.json": "{\"plugins\": {\"lookup\": \"store.client:fetch\", \"upper\": \"store.text:upper\"}, \"fetch\": {\"timeout\": 5}}\n", "store/text.py": "def upper(s):\n    return s.upper()\n",
            "main.py": """
            import store
            from store.plugins import run
            from store.report import report

            handlers = {"fetch": store.fetch}
            print(report([2, 9]))
            print(run("lookup", 3), run("upper", "x"))
            print(handlers["fetch"](id=1), getattr(store, "fetch")(2))
            """, "README.md": "# Store\n\nUse `store.fetch(id)` to get an item; `fetch(9, default=\"?\")` gives a fallback. `Remote().fetch(id)` asks the other shop.\n"})

    def check(d):
        c, o, e = run([sys.executable, "main.py"], d)
        want = "['pear', '?', 'apple', 'remote-5']\nplum X\napple pear"
        if o.strip().replace("\r", "") != want: return f"output changed: {(o + e).strip()[-200:]}"
        bad = py("""
            import inspect, json, store
            from store.client import get_item
            from store.remote import Remote
            import store.client as c
            assert list(inspect.signature(get_item).parameters) == ['item_id', 'default'], 'parameters'
            assert store.get_item is get_item and not hasattr(store, 'fetch') and not hasattr(c, 'fetch'), 'old name still there'
            assert 'get_item' in store.__all__ and 'fetch' not in store.__all__
            assert list(inspect.signature(Remote.fetch).parameters) == ['self', 'id'], 'Remote changed'
            j = json.load(open('config.json')); assert j['plugins']['lookup'] == 'store.client:get_item' and j['fetch'] == {'timeout': 5}
            """, d)
        if bad: return bad
        r = (d / "README.md").read_text("utf-8")
        return None if "store.get_item(item_id)" in r and "get_item(9" in r and "Remote().fetch(id)" in r else "README.md is not right"

    def solve(d):
        def sub(f, *pairs):
            p = d / f; s = p.read_text()
            for a, b in pairs: s = s.replace(a, b)
            p.write_text(s)
        sub("store/__init__.py", ("fetch", "get_item")); sub("store/client.py", ("fetch(id", "get_item(item_id"), ("get(id", "get(item_id")); sub("config.json", ("client:fetch", "client:get_item"))
        sub("store/report.py", ("import fetch", "import get_item"), ("load(id=", "load(item_id="), ("client.fetch", "client.get_item")); sub("main.py", ("store.fetch", "store.get_item"), ("](id=", "](item_id="), ('store, "fetch"', 'store, "get_item"'))
        sub("README.md", ("store.fetch(id)", "store.get_item(item_id)"), ("`fetch(9", "`get_item(9")); sub("store/remote.py", ("store.fetch", "store.get_item"))


@task("final")
class notes_server:
    prompt = """Write server.py, a small web service for notes, using only the Python standard library. `python server.py PORT` listens on 127.0.0.1.
- POST /notes with JSON {"title": text, "tags": [text, ...]} (tags optional) creates a note: status 201 and the note as JSON {"id": number, "title": ..., "tags": [...]}. Ids start at 1 and are never reused. A missing, empty or non-text title, or a body that is not JSON: status 400 with {"error": text}.
- GET /notes lists all notes as {"notes": [...]} in order of id; GET /notes?tag=x only those with that tag. Tags can contain any character, such as `c++` or `ä b`.
- GET /notes/ID and DELETE /notes/ID: the note, or status 204 without a body. Unknown id: status 404 with {"error": text}.
- Any other path: 404; a known path with a method it does not support: 405. All JSON answers have Content-Type application/json.
- Notes are kept in notes.json in the current folder and survive a restart. It must handle many requests at the same time without losing notes."""

    def setup(d):
        pass

    def check(d):
        if not (d / "server.py").exists(): return "no server.py"
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            shutil.copy(d / "server.py", t)
            code = r"""
            import http.client, json, socket, subprocess, sys, time, urllib.parse
            from concurrent.futures import ThreadPoolExecutor
            s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
            def start():
                p = subprocess.Popen([sys.executable, 'server.py', str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                for _ in range(100):
                    try: socket.create_connection(('127.0.0.1', port), 1).close(); return p
                    except OSError: time.sleep(.05)
                p.kill(); raise AssertionError('does not start')
            def call(m, path, body=None, raw=None):
                c = http.client.HTTPConnection('127.0.0.1', port, timeout=10); c.request(m, path, raw if raw is not None else json.dumps(body) if body is not None else None, {'Content-Type': 'application/json'}); r = c.getresponse(); b = r.read(); c.close()
                if b: assert r.getheader('Content-Type', '').startswith('application/json') or r.status in (404, 405), (m, path, 'content type')
                return r.status, (json.loads(b) if b and r.getheader('Content-Type', '').startswith('application/json') else None)
            p = start()
            try:
                assert call('GET', '/notes') == (200, {'notes': []})
                assert call('POST', '/notes', {'title': 'a', 'tags': ['c++', 'ä b']}) == (201, {'id': 1, 'title': 'a', 'tags': ['c++', 'ä b']})
                assert call('POST', '/notes', {'title': 'b'}) == (201, {'id': 2, 'title': 'b', 'tags': []})
                for bad in ({}, {'title': ''}, {'title': 5}, [1]): assert call('POST', '/notes', bad)[0] == 400, ('should be 400', bad)
                x = call('POST', '/notes', raw='{oops'); assert x[0] == 400 and 'error' in x[1]
                for tag in ('c++', 'ä b'): assert [n['id'] for n in call('GET', '/notes?tag=' + urllib.parse.quote(tag))[1]['notes']] == [1], tag
                assert call('GET', '/notes/2')[1]['title'] == 'b' and call('GET', '/notes/9')[0] == 404 and call('GET', '/notes/abc')[0] == 404 and call('GET', '/other')[0] == 404
                assert call('DELETE', '/notes/2') == (204, None) and call('DELETE', '/notes/2')[0] == 404
                assert call('PUT', '/notes', {})[0] == 405 and call('POST', '/notes/1', {})[0] == 405, '405'
                with ThreadPoolExecutor(20) as ex: got = list(ex.map(lambda i: call('POST', '/notes', {'title': f'n{i}'}), range(200)))
                ids = [g[1]['id'] for g in got]; assert sorted(ids) == list(range(3, 203)), 'ids at the same time'
                assert call('DELETE', '/notes/202')[0] == 204
                p.kill(); p.wait(); p = start()
                n = call('GET', '/notes')[1]['notes']; assert [y['id'] for y in n] == [1] + list(range(3, 202)), 'lost after a restart'
                assert call('POST', '/notes', {'title': 'z'})[1]['id'] == 203, 'id reused after a restart'
            finally: p.kill()
            """
            return py(code, t, 120)

    def solve(d):
        put(d, {"server.py": """
            import json, os, sys, threading, urllib.parse
            from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

            lock = threading.Lock()
            db = json.load(open('notes.json', encoding='utf-8')) if os.path.exists('notes.json') else {'next': 1, 'notes': []}

            def save():
                with open('notes.tmp', 'w', encoding='utf-8') as f: json.dump(db, f)
                os.replace('notes.tmp', 'notes.json')

            class H(BaseHTTPRequestHandler):
                def log_message(self, *a): pass
                def send(self, code, obj=None):
                    b = b'' if obj is None else json.dumps(obj).encode()
                    self.send_response(code)
                    if b: self.send_header('Content-Type', 'application/json')
                    self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
                def handle_any(self):
                    body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
                    u = urllib.parse.urlsplit(self.path); parts = u.path.strip('/').split('/')
                    if parts == ['notes']:
                        if self.command == 'GET':
                            tag = urllib.parse.parse_qs(u.query, keep_blank_values=True).get('tag')
                            with lock: return self.send(200, {'notes': [n for n in db['notes'] if not tag or tag[0] in n['tags']]})
                        if self.command != 'POST': return self.send(405, {'error': 'method'})
                        try: x = json.loads(body); assert isinstance(x, dict) and isinstance(x.get('title'), str) and x['title']; tags = x.get('tags', []); assert isinstance(tags, list)
                        except (ValueError, AssertionError): return self.send(400, {'error': 'bad note'})
                        with lock:
                            n = {'id': db['next'], 'title': x['title'], 'tags': tags}; db['next'] += 1; db['notes'].append(n); save()
                        return self.send(201, n)
                    if len(parts) == 2 and parts[0] == 'notes':
                        if self.command not in ('GET', 'DELETE'): return self.send(405, {'error': 'method'})
                        with lock:
                            n = next((n for n in db['notes'] if str(n['id']) == parts[1]), None)
                            if n and self.command == 'DELETE': db['notes'].remove(n); save()
                        return self.send(404, {'error': 'no such note'}) if not n else self.send(204) if self.command == 'DELETE' else self.send(200, n)
                    self.send(404, {'error': 'no such page'})
                do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = handle_any

            class S(ThreadingHTTPServer): request_queue_size = 100
            S(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
            """})


if __name__ == "__main__":
    ok = True
    for name, t in TASKS.items():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            d = Path(d); t.setup(d); s = time.time()
            before = t.check(d); t.solve(d); after = t.check(d)
            good = bool(before) and after is None; ok &= good
            print(f"{'ok ' if good else 'BAD'} {name:16} {time.time() - s:5.1f} s  untouched: {str(before).splitlines()[-1][:70]}" + ("" if after is None else f"\n    reference fails: {after[-400:]}"))
    sys.exit(not ok)
