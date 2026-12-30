"""Many tries at many puzzles in one go (vLLM): python play.py JOB.json      job: model, out, loras {name: folder}, ask [{set, who, most, takes, more, tasks [{id, kind, level, q, key, given}]}]      given = a thought that is ended here: only the answer is asked for
more = two tries again where one was right and one was not. Writes one line per try; "open" = cut at the limit."""
import json, sys, time
from pathlib import Path
import games


def row(s, t, take, text, n, stop):
    if t.get("given"): text = "</think>" + text
    think, sep, said = text.partition("</think>"); think = think.replace("<think>", "").strip(); said = said.replace("<|im_end|>", "").replace("<|endoftext|>", "").strip()
    return dict(set=s["set"], who=s["who"], id=t["id"], kind=t["kind"], level=t["level"], take=take, tokens=n, thinking=think, text=said, end="stop" if stop else "length", cls="open" if not stop else "solved" if sep and games.right(t["kind"], t["key"], games.answer(said)) else "wrong")


def again(rows, s):      # the puzzles with one right and one other try
    n = {}; [n.setdefault(r["id"], set()).add(r["cls"] == "solved") for r in rows if r["set"] == s["set"]]; return [t for t in s["tasks"] if len(n[t["id"]]) == 2]


def write(llm, prompts, params, lora=None, seconds=None):
    """Like llm.generate; with `seconds` it ends after that time and gives None for every thought that is not finished then."""
    if not seconds: return llm.generate(prompts, params, lora_request=lora, use_tqdm=False)
    e, first, end = llm.llm_engine, len(prompts), time.time() + seconds; llm.enqueue(prompts, params, lora_request=lora, use_tqdm=False); got = {}
    while e.has_unfinished_requests():
        for o in e.step():
            if o.finished: got[int(o.request_id)] = o
        if time.time() > end: break
    last = int(next(llm.request_counter)); names = [last - first + i for i in range(first)]; rest = [str(n) for n in names if n not in got]      # the engine counts its requests: 0, 1, 2 ...
    if rest: e.abort_request(rest); print(f">> time is up: {len(rest)} of {first} thoughts were not finished and are left out", flush=True)
    return [got.get(n) for n in names]


def main(j):
    from vllm import LLM, SamplingParams; from vllm.lora.request import LoRARequest
    import torch; t0 = time.time(); L = {n: LoRARequest(n, i + 1, p) for i, (n, p) in enumerate(j["loras"].items())}; llm = LLM(j["model"], dtype="bfloat16" if torch.cuda.get_device_capability()[0] >= 8 else "float16", max_model_len=j.get("longest", 6600), gpu_memory_utilization=.9, max_num_seqs=j.get("seqs", 384), max_num_batched_tokens=8192, generation_config="vllm", disable_log_stats=False, **(dict(enable_lora=True, max_lora_rank=32, max_loras=len(L)) if L else {})); tok = llm.get_tokenizer(); print(f">> model ready in {time.time() - t0:.0f} s", flush=True)

    def tries(W, seconds=None):
        out, t1 = [], time.time()
        for who in dict.fromkeys(s["who"] for s, *_ in W):      # one player after the other: a mix of "no add-on" and "add-on" in one call is not promised by vLLM
            V = [w for w in W if w[0]["who"] == who]; ids = [tok(tok.apply_chat_template([dict(role="user", content=t["q"])], tokenize=False, add_generation_prompt=True) + (f"<think>\n{t['given']}\n</think>\n\n" if t.get("given") else ""), add_special_tokens=False)["input_ids"] for _, t, _ in V]
            R = write(llm, [dict(prompt_token_ids=x) for x in ids], [SamplingParams(temperature=.6, top_p=.95, top_k=20, max_tokens=s["most"], detokenize=False, seed=1000 * k + 7) for s, _, k in V], L[who] if who else None, seconds)
            out += [row(s, t, k, tok.decode(o.token_ids, skip_special_tokens=False), len(o.token_ids), o.finish_reason == "stop") for (s, t, k), r in zip(V, R) if r for o in r.outputs]
        n = sum(r["tokens"] for r in out); print(f">> {len(out)} tries, {n:,} words, {n / (time.time() - t1):.0f} a second", flush=True); return out
    if j.get("budget"):      # a look: first the speed, then as many tries as fit into so many seconds (tasks come well mixed)
        s = j["ask"][0]; W = [(dict(s, most=300), t, k) for k, t in enumerate((s["tasks"] * 9)[:j.get("seqs", 384)])]
        for n in (16, len(W)): t1 = time.time(); m = sum(r["tokens"] for r in tries(W[:n])); v = m / (time.time() - t1); print(f">> {n} at once: {v:.0f} words a second", flush=True)
        keep = int(v * j["budget"] / (.6 * s["most"])); s["tasks"] = s["tasks"][:keep]; print(f">> {len(s['tasks'])} tries fit into {j['budget']} s", flush=True)
    rows = tries([(s, t, k) for s in j["ask"] for t in s["tasks"] for k in range(s["takes"])]); W = [(s, t, s["takes"] + k) for s in j["ask"] if s.get("more") for t in again(rows, s) for k in (0, 1)]; rows += tries(W) if W else []
    Path(j["out"]).write_text("\n".join(map(json.dumps, rows)), "utf-8")


if __name__ == "__main__": main(json.loads(Path(sys.argv[1]).read_text("utf-8")))
