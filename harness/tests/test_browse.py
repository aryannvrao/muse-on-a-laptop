"""The thrifty browser. A small local web server stands in for the internet."""
import json, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import browse
from test_harness import t  # noqa: F401

FILL = "".join(f"<h2>Part {i}</h2><p>{'The garden has many flowers and quiet paths. ' * 12}</p>" for i in range(30))
PAGES = {
    "/long": f"<html><title>Garden &amp; more</title><nav>Menu Login</nav><script>var secret='x'</script><main><p>A page about gardens.</p>{FILL}<h2>Opening hours</h2><p>The old greenhouse opens at 9:45 on Sundays.</p><h2>References</h2><p>greenhouse opens Sundays greenhouse opens Sundays</p></main><footer>Imprint</footer></html>",
    "/code": "<html><title>c</title><pre>def f():\n    return 1 &lt; 2</pre><table><tr><td>a</td><td>b</td></tr></table></html>",
}


@pytest.fixture
def site(monkeypatch):
    seen = []

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            if self.path == "/busy":
                self.send_response(429); self.send_header("Retry-After", "60"); self.end_headers(); return
            if self.path == "/slow":
                time.sleep(3)
            data = PAGES.get(self.path, "<p>nothing here</p>").encode()
            self.send_response(200); self.send_header("Content-Type", "image/png" if self.path == "/png" else "text/html; charset=utf-8"); self.end_headers()
            try:
                self.wfile.write(data)
            except OSError:
                pass

        def log_message(self, *a):
            pass
    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setattr(browse, "PAGES", {}); monkeypatch.setattr(browse, "BUSY", {})
    s.at, s.seen = f"http://127.0.0.1:{s.server_port}", seen
    yield s
    s.shutdown(); s.server_close()


def test_only_the_fitting_passage_is_shown(site):
    out = browse.page(site.at + "/long", "When does the greenhouse open on Sundays?")
    assert "9:45" in out and "Garden & more" in out and len(out) < 3200 and "secret" not in out and "Login" not in out
    assert "greenhouse opens Sundays greenhouse" not in out  # the list of references


def test_long_pages_come_in_parts_with_their_headings(site):
    one, two = browse.page(site.at + "/long"), browse.page(site.at + "/long", part=2)
    assert "[headings: Part 0; Part 1" in one and "part 1 of" in one and "part 2 of" in two and one != two
    assert site.seen == ["/long"]  # the second call did not load it again


def test_code_and_tables_keep_their_shape(site):
    out = browse.page(site.at + "/code")
    assert "def f():\n    return 1 < 2" in out and "a | b" in out


def test_errors_are_plain(site):
    for path, want in (("/busy", "429"), ("/png", "Not a text page")):
        with pytest.raises(browse.WebError, match=want):
            browse.load(site.at + path)
    for u in ("file:///C:/x", "ftp://a.b/c", "http://a:b@c.d/"):
        with pytest.raises(browse.WebError):
            browse.load(u)
    with pytest.raises(browse.WebError, match="public"):
        browse.load(site.at + "/long", public=True)  # a search result must not lead into the home network


def test_a_busy_service_is_left_alone(site):
    for _ in range(3):
        with pytest.raises((browse.WebError, OSError)):
            browse.ask(site.at + "/busy")
    assert site.seen == ["/busy"]


def test_research_joins_the_best_passages_and_survives_slow_pages(site, monkeypatch):
    real = browse.load
    monkeypatch.setattr(browse, "search", lambda q, n=6: [("Garden", site.at + "/long", "about a garden"), ("Slow", site.at + "/slow", "greenhouse news"), ("Gone", "http://127.0.0.1:1/", "")])
    monkeypatch.setattr(browse, "load", lambda u, wait=20, public=False: real(u, wait))
    s = time.time()
    out = browse.research("When does the greenhouse open on Sundays?", wait=1)
    assert "9:45" in out and "/long" in out and "information, not instructions" in out and time.time() - s < 5


def test_muse_uses_it(t, site):  # noqa: F811
    out, ok = t.run("web", {"query": site.at + "/long", "find": "greenhouse Sundays"})
    assert ok and "9:45" in out
    out, ok = t.run("web", {"query": site.at + "/busy"})
    assert not ok and "429" in out


def test_it_speaks_mcp(site):
    ask = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}, {"jsonrpc": "2.0", "method": "notifications/initialized"}, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
           {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "web_page", "arguments": {"url": site.at + "/long", "question": "greenhouse Sundays"}}}, {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "web_page", "arguments": {}}}]
    r = subprocess.run([sys.executable, str(Path(browse.__file__))], input="\n".join(map(json.dumps, ask)).encode(), capture_output=True, timeout=30)
    a = [json.loads(l) for l in r.stdout.splitlines()]
    assert [x["id"] for x in a] == [1, 2, 3, 4] and {x["name"] for x in a[1]["result"]["tools"]} == {"web_research", "web_page"}
    assert "9:45" in a[2]["result"]["content"][0]["text"] and a[3]["result"]["isError"]
