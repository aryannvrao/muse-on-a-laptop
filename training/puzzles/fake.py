"""A pretend engine that knows the right answers, to rehearse the exam's whole chain without Muse. python fake.py INSTANCES_FOLDER PORT [WRONG [slow]]  (WRONG: every such puzzle gets a broken answer; slow: works on without an answer until the last call)"""
import json, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
OWN = sys.argv[1].endswith(".jsonl"); KNOWN = {r["prompt"].strip(): r for r in (map(json.loads, open(sys.argv[1], encoding="utf-8")) if OWN else (json.loads(f.read_text("utf-8")) for f in Path(sys.argv[1]).glob("*.json")))}; WRONG = int(sys.argv[3]) if sys.argv[3:] else 0; SLOW = "slow" in sys.argv; ORDER = {k: i for i, k in enumerate(sorted(KNOWN))}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def log_message(self, *a): pass
    def send(self, d, code=200): b = json.dumps(d).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.send({"status": "ok"} if "health" in self.path else [] if "slots" in self.path else {})
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if "chat/completions" not in self.path: return self.send({"prompt": "<|start|>user"} if "template" in self.path else {}, 404 if "action=restore" in self.path else 200)
        text = "\n".join(str(m.get("content")) for m in q["messages"] if m["role"] == "user"); k = max((k for k in KNOWN if k in text), key=len); r = KNOWN[k]; seen = sum(m["role"] == "tool" for m in q["messages"]); bad = WRONG and ORDER[k] % WRONG == 0
        answer = f"The answer is \\boxed{{{r['answer'] if not bad else 987654321}}}." if OWN else {"satisfiable": r["satisfiable"] != bool(bad), "solution": r["solution"] if r["satisfiable"] and not bad else None, "reasoning": "pretend"}; call = lambda name, args: [{"index": 0, "id": f"c{time.time_ns()}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]
        tools = {t["function"]["name"] for t in q.get("tools") or []}
        if "submit_answer" in tools: m = dict(content=None, tool_calls=call("execute_python", {"code": "import z3, pysat\nprint('solvers are here')"}) if not seen else call("submit_answer", answer))
        elif SLOW and "best answer NOW" not in text and "bash" in tools: m = dict(tool_calls=call("bash", {"command": f"sleep 1; echo still working {seen}"}))
        elif "bash" in tools and not seen and not SLOW: m = dict(tool_calls=call("bash", {"command": f"python -c \"import sys; print(sys.version)\"\ncat > answer.json <<'END'\n{json.dumps(answer)}\nEND\nls"}))
        else: m = dict(content=answer if OWN else json.dumps(answer))
        end = "tool_calls" if m.get("tool_calls") else "stop"; n = len(json.dumps(m)) // 4
        if not q.get("stream"): return self.send(dict(id="x", object="chat.completion", created=0, model="muse", choices=[dict(index=0, finish_reason=end, message=dict(role="assistant", content=m.get("content"), reasoning_content="A program is surer.", **({"tool_calls": m["tool_calls"]} if m.get("tool_calls") else {})))], usage=dict(prompt_tokens=len(text) // 4, completion_tokens=n, total_tokens=n)))
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        for d in (dict(reasoning_content="A program is surer."), m): self.wfile.write(f"data: {json.dumps(dict(id='x', choices=[dict(index=0, delta=d)]))}\n\n".encode())
        self.wfile.write(f"data: {json.dumps(dict(id='x', choices=[dict(index=0, delta={}, finish_reason=end)], timings=dict(predicted_n=n, prompt_n=len(text) // 4, cache_n=0)))}\n\ndata: [DONE]\n\n".encode())


print("pretend engine on", sys.argv[2], len(KNOWN), "puzzles", flush=True); ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), H).serve_forever()
