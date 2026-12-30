"""Which commands ask first. Nothing here is executed."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import safety

ASK = r'''cd ~/Documents && rm -rf photos
cd .. && rm -rf otherproject
for f in a b; do rm -rf "$f"; done
if true; then rm -rf /c/x; fi
{ rm -rf ~/x; }
/bin/rm -rf ~/x
command rm -rf ~/x
find ~ -name '*.txt' | xargs rm -f
powershell -c "rm -r -fo C:/data"
powershell -NoProfile -Command "del C:\data\x.txt"
cmd //c "rmdir /s /q C:\data"
bash -c 'rm -rf /c/data'
eval "rm -rf ~/x"
git -C ../repo push --force
git -C x reset --hard
git reset HEAD~3 --hard
git checkout -- app.py
git checkout HEAD -- app.py
git restore app.py
git branch -D old
curl -sX POST https://a.example/x
curl -sd @data.txt https://a.example/x
curl "https://a.example/?a=1&b=2" -d @f.txt
rm -rf /c
rm -rf */
rm -rf .git
(cd sub; ls); rm -rf ../x
cd sub && rm -rf ../../x
mv notes.txt ../elsewhere.txt
echo x > ../y.txt
cd "$X" && rm -rf data
cd .. && find . -name x -delete
mkdir -p ~/bin && printf 'a' > ~/bin/tool && chmod +x ~/bin/tool
mkdir -p "$HOME/bin"
echo x > "${HOME}/y.txt"
touch ../y.txt
chmod +x ~/x
ln -s a.txt ~/b.txt
powershell -c "New-Item -ItemType Directory C:/data"
python -m pip download abc -d /tmp/x'''.split("\n") + ["curl https://a.example/x \\\n  -d @f.txt", "bash <<'E'\nrm -rf ~/x\nE", "cat > a <<E\n$(rm -rf ~/x)\nE"]

FREE = r'''cd sub && rm -rf build ../dist
rm -rf node_modules dist
rm -f *.pyc
mkdir -p src/new /tmp/x && touch src/new/a.py && chmod +x run.sh && chmod 755 run.sh
ln -s ../data.csv data.csv
python -m pip index versions abc
rm /tmp/a.txt
mkdir -p a && cp x.txt a/
cp ../data.csv .
git checkout main
git branch -d merged
git restore --staged a.py
git -C sub status
curl -fsSL https://a.example/x -o x.html
curl -sT5 http://localhost:80/x
python -m pytest -q > out.txt 2>&1
python x.py 2>/dev/null
awk '$3 > 100' f.txt
node -e "console.log([1].map(a => a/2))"
sed -i 's/a/b/' x.txt
sed -n '/foo/p' x.txt
grep -rn "rm -rf" .
cmd //c "dir /b"
powershell -c "Get-ChildItem"'''.split("\n") + ["cat > README.md <<'E'\ngit push origin main\nrm -rf ~/x\nE\ncat README.md", "python - <<'E'\nd={}\ndel d['%s' % 1]\nE"]


@pytest.fixture
def root(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / ".env").write_text("x")
    (tmp_path / "sub/server.key").write_text("x")
    return tmp_path


@pytest.mark.parametrize("cmd", ASK)
def test_asks(cmd, root):
    assert safety.risk(cmd, root, root)


@pytest.mark.parametrize("cmd", FREE)
def test_free(cmd, root):
    assert safety.risk(cmd, root, root) is None


@pytest.mark.parametrize("cmd", ["cat .env*", "cat .env?", "echo `cat .env`", "echo $(<.env)", "cat<.env", "cat sub/server.key", "cd sub && cat server.key", "cat *.key", "cat $HOME/.ssh/id_rsa",
                                 "python -c \"print(open('.env').read())\"", "python - <<'E'\nprint(open('.env').read())\nE", "cd $X && cat .env"])
def test_secret_files(cmd, root):
    assert safety.secret(cmd, root)


@pytest.mark.parametrize("cmd", ['grep -rn "event.key" src', "jq '.[].key' a.json", 'git commit -m "handle e.key"', "python -c 'print(row.key)'", 'node -e "`${e.key}`"',
                                 "cat > .gitignore <<'E'\n.env\nE", "cat .env.example", "ls"])
def test_no_secret_meant(cmd, root):
    assert safety.secret(cmd, root) is None
