"""Puts Muse in a lasting place (.muse-harness/app in your user folder) and makes shortcuts on the desktop and in the start menu.

`python install.py` installs or updates, `python install.py --remove` takes the program and the shortcuts away again (conversations stay)."""
import argparse, shutil, struct, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = Path.home() / ".muse-harness/app"
ENGINE = Path.home() / ".muse-harness/engine"
FIRST = Path.home() / ".lmstudio/extensions/backends/llama.cpp-win-x86_64-vulkan-avx2-muse-1.0.0/muse"  # engine v1, which v2 is built on
PARTS = ["agent.py", "app.py", "browse.py", "compare.py", "desk.py", "docs.py", "engine.py", "extra.py", "job.py", "lessons.py", "muse.py", "peek.py", "remote.py", "safety.py", "shift.py", "book.py", "tools.py", "vary.py", "README.md", "ui", "commands"]
LINKS = """
param($exe, $script, $folder, $icon, $remove)
$ErrorActionPreference = 'Stop'
foreach ($place in 'Desktop', 'Programs') {
  $f = Join-Path ([Environment]::GetFolderPath($place)) 'Muse.lnk'
  if ($remove) { if (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f -Confirm:$false }; continue }
  $s = (New-Object -ComObject WScript.Shell).CreateShortcut($f)
  $s.TargetPath = $exe; $s.Arguments = '"' + $script + '"'; $s.WorkingDirectory = $folder; $s.IconLocation = $icon; $s.Description = 'Muse, your own coding agent'
  $s.Save(); $f
}
"""


def icon(path, n=64):
    """The M from ui/muse.svg as a Windows icon, drawn without extra packages."""
    def dist(x, y, a, b):
        t = max(0, min(1, ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)))
        return ((x - a[0] - t * (b[0] - a[0])) ** 2 + (y - a[1] - t * (b[1] - a[1])) ** 2) ** 0.5
    pts, rows = [(7, 23), (7, 10), (16, 18), (25, 10), (25, 23)], []
    for j in range(n):
        for i in range(n):
            x, y = (i + 0.5) * 32 / n, 32 - (j + 0.5) * 32 / n  # bitmaps start at the bottom
            dx, dy = max(8 - x, 0, x - 24), max(8 - y, 0, y - 24)
            tile = max(0, min(1, (8 - (dx * dx + dy * dy) ** 0.5) * n / 32 + 0.5))
            ink = max(0, min(1, (1.6 - min(dist(x, y, a, b) for a, b in zip(pts, pts[1:]))) * n / 32 + 0.5))
            r, g, b = (round(c + (255 - c) * ink) for c in (13, 110, 110))
            rows.append(bytes((b, g, r, round(255 * tile))))
    data = struct.pack("<IiiHHIIiiII", 40, n, n * 2, 1, 32, 0, 0, 0, 0, 0, 0) + b"".join(rows) + bytes(n * n // 8)
    path.write_bytes(struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", n, n, 0, 0, 1, 32, len(data), 22) + data)


def engine():
    """Engine v2: Intel's runtime files from the first version, and the changed files from the folder engine/."""
    if not (HERE / "engine").is_dir():
        return "Engine: unchanged"
    if not (FIRST.is_dir() or ENGINE.is_dir()):
        sys.exit(f"The first Muse engine is missing: {FIRST}")
    new = ENGINE.with_name("engine.new")
    shutil.rmtree(new, ignore_errors=True)
    shutil.copytree(FIRST if FIRST.is_dir() else ENGINE, new)
    for f in (HERE / "engine").iterdir():
        shutil.copy2(f, new / f.name)
    try:
        shutil.rmtree(ENGINE, ignore_errors=False) if ENGINE.is_dir() else None
    except OSError:
        shutil.rmtree(new, ignore_errors=True)
        sys.exit("Muse is running. Close it (Engine > Stop) and install again.")
    new.rename(ENGINE)
    return f"Engine: {ENGINE}"


def links(remove=False):
    exe = Path(sys.executable).with_name("pythonw.exe")
    script = APP / "links.ps1"
    script.write_text(LINKS, "utf-8")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), str(exe), str(APP / "app.py"), str(Path.home()), str(APP / "muse.ico")] + (["1"] if remove else []), capture_output=True, text=True)
    script.unlink()
    if r.returncode:
        sys.exit(r.stderr.strip())
    return r.stdout.split("\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--remove", action="store_true")
    a = p.parse_args()
    if a.remove:
        if APP.is_dir():
            links(remove=True)
            shutil.rmtree(APP)
            shutil.rmtree(ENGINE, ignore_errors=True)
        return print("Removed. Your conversations are still in", APP.parent)
    if HERE == APP.resolve():
        sys.exit("This is the installed copy. Run install.py from the folder with the newer version.")
    new = APP.with_name("app.new")
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir(parents=True)
    for n in PARTS:
        (shutil.copytree if (HERE / n).is_dir() else shutil.copy2)(HERE / n, new / n)
    icon(new / "muse.ico")
    shutil.rmtree(APP, ignore_errors=True)
    new.rename(APP)
    print("Installed in", APP)
    print(engine())
    print("\n".join("Shortcut: " + l.strip() for l in links() if l.strip()))


if __name__ == "__main__":
    main()
