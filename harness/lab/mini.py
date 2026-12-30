"""The unchanged mini-swe-agent (pip, version 3.1.0) on the same jobs, the same engine and the same limits of thinking as our agent; returns the same row as bench/run.py."""
import json, tempfile, time
from pathlib import Path

import yaml

import engine as eng
from run import outside
from tasks import TASKS

VERSION = "3.1.0"


def one(mode, name, keep, lane, seconds, think="high"):
    import minisweagent
    from minisweagent.agents.default import DefaultAgent
    from minisweagent.environments.local import LocalEnvironment
    from minisweagent.models.litellm_model import LitellmModel
    assert minisweagent.__version__ == VERSION, minisweagent.__version__
    c = yaml.safe_load((Path(minisweagent.__file__).parent / "config/mini.yaml").read_text("utf-8"))
    t, work = TASKS[name], Path(tempfile.mkdtemp(prefix=f"mini-{name}-")) / name
    state = keep / f"{mode}-{name}-{int(time.time())}-{lane}"
    work.mkdir()
    state.mkdir(parents=True, exist_ok=True)
    t.setup(work)
    same = {"id_slot": lane, "cache_prompt": True, "reasoning_format": "auto", "reasoning_budget_tokens": 12000, "reasoning_budget_message": " I have thought long enough; now the next step.",
            "chat_template_kwargs": {"reasoning_effort": think}}  # as engine.chat sends it for our agent
    model = LitellmModel(model_name="openai/muse", context_window=eng.CTX, cost_tracking="ignore_errors",
                         **{**c["model"], "model_kwargs": {**c["model"]["model_kwargs"], "api_base": f"http://127.0.0.1:{eng.PORT}/v1", "api_key": "none", "max_tokens": 17000, "timeout": 1800, "extra_body": same}})
    a = DefaultAgent(model, LocalEnvironment(cwd=str(work), **c["environment"]), **{**c["agent"], "step_limit": 80, "cost_limit": 0, "wall_time_limit_seconds": seconds, "output_path": state / "run.json"})
    t0, how = time.time(), ""
    try:
        how = a.run(t.prompt).get("exit_status", "")
    except Exception as e:  # its own loop gives up on errors of the engine, too
        how = f"{type(e).__name__}: {str(e)[:200]}"
    took = time.time() - t0
    try:
        bad = t.check(work)
    except Exception as e:
        bad = f"check failed: {type(e).__name__}: {e}"
    use = [u for m in a.messages if isinstance(r := (m.get("extra") or {}).get("response"), dict) and (u := r.get("usage"))]
    cached = lambda u: (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    calls = [m for m in a.messages if m.get("role") == "tool"]
    written = sum(u["completion_tokens"] for u in use)
    (state / "check.txt").write_text(f"{how}\n{bad or 'passed'}\n", "utf-8")
    return {"mode": mode, "task": name, "group": t.group, "peeked": outside(a.messages, t.group), "ok": bad is None, "why": bad and bad.strip().splitlines()[-1][:200], "minutes": round(took / 60, 2), "how": how, "steps": a.n_calls, "calls": len(calls),
            "failed_calls": sum((m.get("extra") or {}).get("returncode", 0) != 0 for m in calls), "written": written, "read": sum(u["prompt_tokens"] - cached(u) for u in use), "reused": sum(map(cached, use)),
            "checks": 0, "shortened": 0, "speed": round(written / max(took, .1), 1), "log": state.name}
