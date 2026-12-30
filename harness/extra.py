"""Uses the tool servers from LM Studio's mcp.json. Each one starts only when Muse needs it."""
import json, math, os, queue, re, threading, time
from pathlib import Path

from job import Job, program


START = 40  # seconds a tool server may take to start


class Server:
    def __init__(self, name, cfg, stop=None):
        self.name, self.id, self.lines = name, 0, queue.Queue()
        exe = program(cfg["command"])
        if not exe:
            raise RuntimeError(f"{cfg['command']} is not installed")
        self.job = Job([exe, *cfg.get("args", [])], None, cfg.get("cwd"), {**os.environ, **cfg.get("env", {})}, pipes=True)
        self.p = self.job.p
        threading.Thread(target=self.listen, daemon=True).start()
        try:
            self.ask("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "muse-harness", "version": "1"}}, START, stop)
            self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except (RuntimeError, OSError):
            self.job.kill()
            raise

    def listen(self):
        for l in self.p.stdout:
            try:
                self.lines.put(json.loads(l))
            except ValueError:
                pass
        self.lines.put(None)

    def send(self, m):
        self.p.stdin.write((json.dumps(m) + "\n").encode("utf-8"))
        self.p.stdin.flush()

    def ask(self, method, params, timeout=120, stop=None):
        self.id += 1
        self.send({"jsonrpc": "2.0", "id": self.id, "method": method, "params": params})
        end = time.time() + timeout
        while True:
            try:
                m = self.lines.get(timeout=0.2)
            except queue.Empty:
                stopped = stop is not None and stop.is_set()
                if not stopped and time.time() < end:
                    continue
                self.send({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": self.id}})
                raise RuntimeError("stopped by the user" if stopped else f"{self.name} did not answer within {timeout} s") from None
            if m is None:
                raise RuntimeError(f"{self.name} stopped")
            if m.get("id") == self.id and ("result" in m or "error" in m):
                if "error" in m:
                    raise RuntimeError(m["error"].get("message", "error"))
                return m["result"]
            if "id" in m and "method" in m:  # a question from the server that we don't support
                self.send({"jsonrpc": "2.0", "id": m["id"], "error": {"code": -32601, "message": "not supported"}})

    def tools(self, stop=None):
        out, cursor = [], None
        while True:
            r = self.ask("tools/list", {"cursor": cursor} if cursor else {}, 60, stop)
            out += r.get("tools", [])
            cursor = r.get("nextCursor")
            if not cursor:
                return out


class Extra:
    def __init__(self, config, cache):
        self.config, self.cache, self.running, self.known, self.broken = Path(config), Path(cache), {}, None, {}
        try:
            self.servers = {k: v for k, v in json.loads(self.config.read_text("utf-8")).get("mcpServers", {}).items() if v.get("command") and not v.get("disabled")}
        except (OSError, ValueError):
            self.servers = {}

    def available(self):
        return bool(self.servers)

    def server(self, name, stop=None):
        s = self.running.get(name)
        if not s or s.p.poll() is not None:
            s = self.running[name] = Server(name, self.servers[name], stop)
        return s

    def lists(self, stop=None):
        """Tool descriptions of every server, kept on disk so that they don't all have to start."""
        if self.known is not None:
            return self.known
        stamp = f"{self.config.stat().st_mtime}"
        try:
            old = json.loads(self.cache.read_text("utf-8"))
            if old["stamp"] == stamp and set(old["tools"]) == set(self.servers):
                self.known = old["tools"]
                return self.known
        except (OSError, ValueError, KeyError):
            pass
        tools = {}
        for name in self.servers:
            try:
                tools[name] = [{k: t.get(k) for k in ("name", "description", "inputSchema")} for t in self.server(name, stop).tools(stop)]
            except (OSError, RuntimeError) as e:
                if stop is not None and stop.is_set():
                    raise
                self.broken[name] = str(e)[:150]  # not tried again in this session
        self.known = tools
        if not self.broken:
            self.cache.parent.mkdir(parents=True, exist_ok=True)
            self.cache.write_text(json.dumps({"stamp": stamp, "tools": tools}), "utf-8")
        return tools

    def find(self, query, most=6, stop=None):
        lists = self.lists(stop)
        note = "".join(f"\n[{k} does not work: {v}]" for k, v in self.broken.items())
        tools = [(server, t, split(f"{server} {t['name']}"), split((t["description"] or "")[:160])) for server, l in lists.items() for t in l]
        rare = {w: math.log(1 + len(tools) / (1 + sum(w in n or w in d for _, _, n, d in tools))) for w in split(query)}
        scored = []
        for server, t, name, desc in tools:
            # words in the name count most; big servers must not win just by having many tools
            score = sum(r * ((3 / len(name) ** 0.5 if w in name else 0) + (w in desc) + 2 * (w == server)) for w, r in rare.items())
            if score:
                scored.append((-score, len(scored), server, t))
        if not scored:
            return "No match. Tool groups: " + "; ".join(f"{s} ({len(t)} tools, e.g. {', '.join(x['name'] for x in t[:4])})" for s, t in lists.items()) + note
        rows = []
        for _, _, server, t in sorted(scored)[:most]:
            schema = t["inputSchema"] or {}
            need = schema.get("required", [])
            params = ", ".join(f"{k}{'' if k in need else '?'}: {kind(v)}" for k, v in schema.get("properties", {}).items())
            rows.append(f"{server}.{t['name']}({params})\n  {' '.join((t['description'] or '').split())[:300]}")
        return "\n".join(rows) + note

    def needs_ok(self, name):
        server = name.split(".")[0]
        return f"uses your {server} tools" if server in self.servers else None

    def call(self, name, arguments, stop=None):
        server, _, tool = name.partition(".")
        if server not in self.servers or not tool:
            return f"There is no tool {name}. Use find_tools and copy the full name, for example server.tool."
        r = self.server(server, stop).ask("tools/call", {"name": tool, "arguments": arguments or {}}, 300, stop)
        parts = [c.get("text") or f"[{c.get('type')} result, not shown]" for c in r.get("content", [])]
        if not parts and r.get("structuredContent"):
            parts = [json.dumps(r["structuredContent"], ensure_ascii=False)]
        return ("[error] " if r.get("isError") else "") + "\n".join(parts)

    def close(self):
        for s in self.running.values():
            s.job.kill()


def split(s):
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 2} - {"the", "and", "for", "with", "from", "thi", "that", "tool"}


def kind(v):
    if "enum" in v:
        return "|".join(map(str, v["enum"][:8]))
    t = v.get("type") or "any"
    return "/".join(t) if isinstance(t, list) else t
