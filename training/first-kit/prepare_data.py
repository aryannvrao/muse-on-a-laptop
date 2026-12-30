"""Turn public tool-use conversations into Muse Glimmer 1.5 training examples.

Source: interstellarninja/hermes_reasoning_tool_use (Apache-2.0).
Only tool calls and final replies are trained on. The source's reasoning was written by a
much smaller model, so it is kept as context but never used as a training target.
"""
import hashlib
import json
import re

DATASET = "interstellarninja/hermes_reasoning_tool_use"
# Share of each scenario in the training set. "relevance" means no tool fits; too much of it
# teaches the model to refuse, so it is kept small.
MIX = {"single": 0.30, "multistep": 0.30, "multiturn": 0.25, "relevance": 0.15}

TYPES = {"str": "string", "string": "string", "text": "string", "int": "integer", "integer": "integer",
         "float": "number", "number": "number", "double": "number", "bool": "boolean", "boolean": "boolean",
         "list": "array", "array": "array", "tuple": "array", "set": "array", "dict": "object", "object": "object"}
PY = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}


class Skip(Exception):
    """This conversation is not usable; the message says why."""


def clean_type(t):
    """'str, optional' -> ('string', True); 'List[int]' -> ('array', False)."""
    t = str(t or "string").strip()
    optional = "optional" in t.lower()
    m = re.match(r"(?:optional\[)?\s*([a-z]+)", t.lower().replace("optional,", ""))
    return TYPES.get(m.group(1) if m else "", "string"), optional


def clean_prop(p):
    if not isinstance(p, dict):
        return {"type": "string"}, True
    kind, optional = clean_type(p.get("type"))
    out = {"type": kind}
    if p.get("description"):
        out["description"] = str(p["description"])
    if isinstance(p.get("enum"), list) and p["enum"]:
        out["enum"] = p["enum"]
    if kind == "array" and isinstance(p.get("items"), dict):
        out["items"] = clean_prop(p["items"])[0]
    if kind == "object" and isinstance(p.get("properties"), dict):
        out["properties"] = {k: clean_prop(v)[0] for k, v in p["properties"].items()}
    return out, optional or p.get("default") not in (None, "")


def clean_tool(t):
    """The source mixes several schema styles. Return one standard JSON-schema function."""
    f = t.get("function", t)
    if not isinstance(f, dict) or not f.get("name"):
        raise Skip("bad tool definition")
    p = f.get("parameters") or {}
    props = p.get("properties") if isinstance(p.get("properties"), dict) else {
        k: v for k, v in p.items() if isinstance(v, dict)}
    required = p.get("required") or f.get("required")
    cleaned, guessed = {}, []
    for k, v in props.items():
        cleaned[k], optional = clean_prop(v)
        if not optional:
            guessed.append(k)
    if isinstance(required, list):
        required = [k for k in required if k in cleaned]
    else:
        required = guessed
    return {"type": "function", "function": {
        "name": str(f["name"]), "description": str(f.get("description") or ""),
        "parameters": {"type": "object", "properties": cleaned, "required": required}}}


def check_call(call, tools):
    f = tools.get(call["name"])
    if f is None:
        raise Skip("calls a tool that does not exist")
    schema, args = f["parameters"], call["arguments"]
    if not isinstance(args, dict):
        raise Skip("arguments are not an object")
    if set(args) - set(schema["properties"]):
        raise Skip("unknown argument")
    if set(schema["required"]) - set(args):
        raise Skip("missing required argument")
    for k, v in args.items():
        s = schema["properties"][k]
        if not isinstance(v, PY[s["type"]]) or (isinstance(v, bool) and s["type"] != "boolean"):
            raise Skip("argument has the wrong type")
        if "enum" in s and v not in s["enum"]:
            raise Skip("argument not in the allowed values")


def parse_json(text):
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        raise Skip("broken JSON") from None


def parse_assistant(text, tools):
    m = re.match(r"\s*<think>(.*?)</think>(.*)$", text, re.S)
    thought, rest = (m.group(1).strip(), m.group(2)) if m else ("", text)
    if "<think>" in rest or "</think>" in rest:
        raise Skip("unclosed thinking")
    calls = []
    for raw in re.findall(r"<tool_call>(.*?)</tool_call>", rest, re.S):
        c = parse_json(raw)
        if not isinstance(c, dict) or "name" not in c:
            raise Skip("broken tool call")
        c = {"name": c["name"], "arguments": c.get("arguments") or {}}
        check_call(c, tools)
        calls.append({"type": "function", "function": c})
    body = re.sub(r"<tool_call>.*?</tool_call>", "", rest, flags=re.S).strip()
    if "<tool_call>" in body or "</tool_call>" in body:
        raise Skip("broken tool call")
    if not calls and not body:
        raise Skip("empty reply")
    msg = {"role": "assistant", "content": body}
    if thought:
        msg["reasoning_content"] = thought
    if calls:
        msg["tool_calls"] = calls
    return msg


def parse_tool_results(text, pending):
    out = []
    for raw in re.findall(r"<tool_response>(.*?)</tool_response>", text, re.S):
        r = parse_json(raw)
        if not isinstance(r, dict) or "content" not in r:
            raise Skip("broken tool result")
        c = r["content"]
        out.append({"role": "tool", "name": str(r.get("name") or ""),
                    "content": c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)})
    if [m["name"] for m in out] != pending:
        raise Skip("tool results do not match the calls")
    return out


def convert(row):
    """One source row -> {"messages", "tools", "scenario", "key"}, or raise Skip."""
    raw = parse_json(row["tools"])
    if not isinstance(raw, list) or not raw:
        raise Skip("no tools")
    tools = [clean_tool(t) for t in raw]
    by_name = {t["function"]["name"]: t["function"] for t in tools}
    if len(by_name) != len(tools):
        raise Skip("duplicate tool names")

    messages, pending = [], []
    for turn in row["conversations"]:
        who, text = turn["from"], turn["value"]
        if who == "system":
            continue  # it describes a different tool-call format
        last = messages[-1]["role"] if messages else None
        if who == "human":
            if pending or last == "user":
                raise Skip("turns out of order")
            messages.append({"role": "user", "content": text.strip()})
        elif who == "tool":
            messages += parse_tool_results(text, pending)
            pending = []
        elif who == "gpt":
            if last == "assistant":
                break  # the source sometimes repeats its closing message
            if last is None or pending:
                raise Skip("turns out of order")
            msg = parse_assistant(text, by_name)
            pending = [c["function"]["name"] for c in msg.get("tool_calls", [])]
            messages.append(msg)
        else:
            raise Skip("unknown speaker")
    if not messages or messages[-1]["role"] != "assistant":
        raise Skip("does not end with the assistant")

    scenario = row["scenario_category"]
    if (scenario == "relevance") == any(m.get("tool_calls") for m in messages):
        raise Skip("label does not match the content")
    first = messages[0]["content"].lower()
    return {"messages": messages, "tools": tools, "scenario": scenario,
            "key": hashlib.sha256(re.sub(r"\W+", " ", first).encode()).hexdigest()}


def choose_effort(ex):
    """A quarter of examples answer directly at "low"; the rest keep their thinking as context."""
    n = int(ex["key"][:8], 16)
    if n % 4 == 0:
        messages = [{k: v for k, v in m.items() if k != "reasoning_content"} for m in ex["messages"]]
        return messages, "low"
    return ex["messages"], ("medium", "high", "xhigh")[n // 4 % 3]


def label_ids(ids, start, end_ids, message, decode):
    """Training targets: assistant tool calls and replies. Everything else is -100 (ignored).

    A turn is <start>HEADER<message>BODY<end>. "assistant to=self" (thinking) is ignored.
    """
    labels, i = [-100] * len(ids), 0
    while i < len(ids):
        if ids[i] != start:
            i += 1
            continue
        try:
            m = ids.index(message, i)
        except ValueError:
            break
        e = next((j for j in range(m, len(ids)) if ids[j] in end_ids), None)
        if e is None:
            break
        header = decode(ids[i + 1:m]).strip()
        if header.startswith("assistant") and header != "assistant to=self":
            labels[i + 1:e + 1] = ids[i + 1:e + 1]
        i = e + 1
    return labels


def build(rows, render, count_tokens, n_train, n_test, max_len, log=print):
    """Pick a balanced set. render(messages, tools, effort) -> text."""
    want = {s: round(MIX[s] * (n_train + n_test)) for s in MIX}
    got = {s: [] for s in MIX}
    seen, skipped = set(), {}
    for row in rows:
        s = row["scenario_category"]
        if s not in want or len(got[s]) >= want[s]:
            if all(len(got[k]) >= want[k] for k in want):
                break
            continue
        try:
            ex = convert(row)
            if ex["key"] in seen:
                raise Skip("duplicate question")
            messages, effort = choose_effort(ex)
            text = render(messages, ex["tools"], effort)
            if count_tokens(text) > max_len:
                raise Skip("too long")
        except Skip as why:
            skipped[str(why)] = skipped.get(str(why), 0) + 1
            continue
        seen.add(ex["key"])
        got[s].append({"text": text, "scenario": s})
    log("kept", {s: len(v) for s, v in got.items()}, "wanted", want)
    log("skipped", dict(sorted(skipped.items(), key=lambda x: -x[1])))
    # The test share comes off the front of every scenario; the rest is shuffled for training.
    train, test = [], []
    for s, v in got.items():
        k = round(MIX[s] * n_test)
        test += v[:k]
        train += v[k:]
    train.sort(key=lambda x: hashlib.sha256(x["text"].encode()).hexdigest())
    return train, test
