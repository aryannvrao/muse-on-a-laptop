"""Does the standard harness run with our engine's kind of answers? A pretend engine, no model."""
import http.server, json, os, threading
from pathlib import Path

SAY, seen = ['echo "not known" > answer.txt', "false", "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"], []


class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        n = len(seen)
        call = {"id": f"c{n}", "type": "function", "function": {"name": "bash", "arguments": json.dumps({"command": SAY[n - 1]})}}
        b = json.dumps({"id": "x", "object": "chat.completion", "created": 1, "model": "muse", "choices": [{"index": 0, "finish_reason": "tool_calls", "message": {"role": "assistant", "content": "", "reasoning_content": f"thought {n}", "tool_calls": [call]}}],
                        "usage": {"prompt_tokens": 100 * n, "completion_tokens": 10, "total_tokens": 100 * n + 10, "prompt_tokens_details": {"cached_tokens": 100 * (n - 1)}}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


s = http.server.ThreadingHTTPServer(("127.0.0.1", int(os.environ["MUSE_PORT"])), H)
threading.Thread(target=s.serve_forever, daemon=True).start()
import sys
sys.path.insert(0, str(Path(__file__).parent / "bench"))
import fair, mini
r = mini.one("mini", "no_such_function", Path("/tmp/mini-test"), 3, 60)
print(r)
assert r["ok"] and r["how"] == "Submitted" and (r["steps"], r["calls"], r["failed_calls"], r["written"], r["read"], r["reused"]) == (3, 2, 1, 30, 300, 300), r
b = seen[1]
assert b["id_slot"] == 3 and b["chat_template_kwargs"] == {"reasoning_effort": "high"} and b["reasoning_budget_tokens"] == 12000 and b["max_tokens"] == 17000, b
print("thoughts of earlier steps are sent back:", any(m.get("reasoning_content") for m in b["messages"]), "| tools:", [t["function"]["name"] for t in b["tools"]])
print("test_mini.py: PASSED")
