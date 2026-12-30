import { markdown, code } from "/ui/text.js";

const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...kids.flat().filter(k => k !== null && k !== undefined && k !== false));
  return e;
};
const app = { state: null, chat: null, events: [], nodes: [], status: null, tab: "plan", shown: "", files: [], waiting: [], opened: new Set() };

// ---- talking to the server ----
async function get(path, q = {}) {
  const r = await fetch(`/api/${path}?${new URLSearchParams(q)}`);
  const d = await r.json();
  if (!r.ok) throw new Error(d.error);
  return d;
}
async function post(path, body = {}) {
  const r = await fetch(`/api/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await r.json();
  if (!r.ok) throw new Error(d.error);
  return d;
}
let toastTimer;
function toast(text) {
  $("toast").textContent = text; $("toast").hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { $("toast").hidden = true; }, 6000);
}
const safely = fn => async (...a) => { try { return await fn(...a); } catch (e) { toast(e.message || String(e)); } };

function listen() {
  const s = new EventSource("/api/live");
  s.onmessage = m => {
    const d = JSON.parse(m.data);
    if (d.op === "hello") return refresh();
    if (d.op === "engine") { app.state.engine = d.engine; return drawEngine(); }
    if (d.op === "remote") { app.state.remote = d.remote; return drawPhone(); }
    if (d.op === "sessions") return loadList();
    if (d.op === "status") { const i = app.state?.sessions.find(x => x.id === d.sid); if (i && i.state !== d.status.state) loadList(); }
    if (!app.chat || d.sid !== app.chat.id) { if (d.op === "add" && d.e.state === "running" && d.e.k !== "tool") loadList(); return; }
    if (app.waiting) app.waiting.push(d); else take(d);
  };
}
const refresh = safely(async () => {
  app.state = await get("state");
  drawEngine(); drawPhone(); drawList();
  if (app.chat?.id) await open(app.chat.id, true); else start();
});
let listTimer;
const loadList = () => { clearTimeout(listTimer); listTimer = setTimeout(safely(async () => { app.state = await get("state"); drawList(); drawEngine(); }), 150); };

function take(d) {
  if (d.rev <= app.chat.rev) return;
  app.chat.rev = d.rev;
  const stick = atEnd();
  if (d.op === "add") { app.events[d.i] = d.e; put(d.i); if (app.events[d.i - 1]?.k === "done") put(d.i - 1); }
  else if (d.op === "more") { app.events[d.i].text += d.text; later(d.i); }
  else if (d.op === "set") { app.events[d.i] = d.e; put(d.i); if (d.e.k === "tool" && ["edit", "write"].includes(d.e.name) && app.tab === "changes") drawPanel(); }
  else if (d.op === "status") { app.status = d.status; drawStatus(); }
  else if (d.op === "show") { app.shown = d.path; showTab("preview"); }
  if (stick) toEnd();
}

// ---- the list ----
const names = { bash: "Run", read: "Read", edit: "Edit", write: "Write", compare: "Compare", search: "Search", web: "Web", plan: "Plan", ask_user: "Question", helpers: "Helpers", write_files: "Write together", remember: "Remember", show: "Show", find_tools: "Look for tools", use_tool: "Use" };
const last = p => p.replace(/[\\/]+$/, "").split(/[\\/]/).pop() || p;
function drawList(found) {
  const groups = new Map();
  for (const s of found || app.state.sessions) (groups.get(s.folder) || groups.set(s.folder, []).get(s.folder)).push(s);
  $("list").replaceChildren(...[...groups].flatMap(([folder, items]) => [el("h2", { textContent: last(folder), title: folder }), ...items.map(item)]));
  if (found && !found.length) $("list").replaceChildren(el("p", { className: "empty", textContent: "Nothing found." }));
}
function item(s) {
  const e = el("div", { className: "item", role: "button", tabIndex: 0, title: s.title, onclick: () => open(s.id), onkeydown: x => { if (x.key === "Enter" && x.target === e) open(s.id); } },
    s.state !== "idle" && el("i", { className: `dot ${s.waiting ? "needs" : "working"}`, title: s.waiting ? "Waiting for you" : "Working" }),
    el("span", {}, s.title, s.part && el("small", { textContent: s.part })),
    el("button", { className: "quiet more", textContent: "✎", title: "Rename", onclick: x => { x.stopPropagation(); const t = prompt("New name", s.title); if (t) safely(post)("rename", { id: s.id, title: t }); } }),
    el("button", { className: "quiet more", textContent: "×", title: "Delete", onclick: safely(async x => { x.stopPropagation(); if (confirm(`Delete “${s.title}”? The files in your folder stay.`)) { await post("delete", { id: s.id }); if (app.chat?.id === s.id) start(); } }) }));
  if (app.chat?.id === s.id) e.setAttribute("aria-current", "true");
  return e;
}
function drawEngine() {
  const e = app.state.engine, words = { off: "Muse is not loaded", starting: "Loading Muse…", ready: "Muse is ready" };
  $("engine").replaceChildren(el("div", {}, el("i", { className: `dot ${e.state}` }), el("span", { textContent: words[e.state] }), el("span", { className: "grow" }),
    e.state === "ready" ? el("button", { className: "quiet", textContent: "Unload", title: "Give its 16 GB of memory back", onclick: () => safely(post)("engine", { do: "stop" }) }) : e.state === "off" ? el("button", { className: "quiet", textContent: "Load", onclick: () => safely(post)("engine", { do: "start" }) }) : ""),
    e.doing && el("div", { className: "doing" }, el("i", { className: "dot working" }), el("span", { textContent: e.doing }), el("span", { className: "grow" }), el("button", { className: "quiet", textContent: "Stop", onclick: () => safely(post)("shift", { do: "stop" }) })),
    e.note ? el("p", { textContent: e.note }) : "");
  $("shift").textContent = `Second shift: ${e.shift ? "on" : "off"}`;
  $("shift").title = "While you read, a second Muse does the same job without knowing the answer. Where the two contradict each other, it looks at the source and tells you. It also gets to know the folder. It only looks and changes nothing; your next message stops it. Works by itself only with the charger connected and never beside a full-screen game.";
}
$("shift").onclick = () => safely(post)("shift", { do: app.state.engine.shift ? "off" : "on" });

// ---- the phone ----
function drawPhone() {
  const r = app.state.remote, box = $("phone-box"), paired = !!r.name;
  $("phone").textContent = r.note ? "Phone: problem" : r.on ? (paired ? "Phone: connected" : "Phone: waiting for your code") : "Phone: off";
  if (!box.open) return;
  const act = (textContent, body, className = "") => el("button", { type: "button", className, textContent, onclick: safely(async () => { app.state.remote = await post("remote", body); drawPhone(); }) });
  const parts = [];
  if (r.note) parts.push(el("p", { className: "bad", textContent: r.note }));
  if (!r.bot) {
    const key = el("input", { type: "password", autocomplete: "off", placeholder: "Paste the key here", "ariaLabel": "The bot's key" });
    const go = safely(async () => { if (!key.value.trim()) return; app.state.remote = await post("remote", { key: key.value }); drawPhone(); });
    key.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); go(); } };
    parts.push(el("p", { textContent: "Text Muse from Telegram, from anywhere. It needs a bot of your own, which is free:" }),
      el("ol", {}, el("li", { textContent: "In Telegram, open @BotFather (the one with the blue tick) and send /newbot." }), el("li", { textContent: "Give it any name, and a username that ends in “bot”." }), el("li", { textContent: "BotFather answers with a key. Paste it here and tell it to nobody." })),
      key, el("p", {}, el("button", { type: "button", className: "main", textContent: "Connect", onclick: go })));
  } else {
    if (r.on && !paired) parts.push(r.code ? el("p", {}, `Open @${r.bot} in Telegram, press Start and send this code within 10 minutes:`, el("div", { className: "number", textContent: r.code })) : el("p", {}, "The code is used up. ", act("New code", { do: "on" })));
    else parts.push(el("p", { textContent: r.on ? `${r.name} can text Muse through @${r.bot}.` : `Off. @${r.bot} does not answer.` }));
    parts.push(el("div", { className: "buttons" }, r.on ? act("Turn off", { do: "off" }) : act("Turn on", { do: "on" }, "main"), act("Remove phone", { do: "forget" }),
      r.on && el("button", { type: "button", textContent: "Quit Muse", title: "End Muse completely. The phone works again when you next open the app.", onclick: safely(async () => { await post("quit"); window.close(); }) })));
  }
  parts.push(el("p", {}, el("small", { textContent: "While this is on, Muse goes on running when you close the window, and it frees its memory after 20 minutes without work. To end it completely, press Quit Muse here. The laptop must be on and online: with a closed lid it sleeps. What you write and what Muse answers passes through Telegram's servers, so keep passwords out of it." })),
    el("p", {}, el("button", { type: "button", textContent: "Close", onclick: () => box.close() })));
  box.replaceChildren(el("h2", { textContent: "Text Muse from your phone" }), ...parts);
}
$("phone").onclick = () => { $("phone-box").showModal(); drawPhone(); };

// ---- a conversation ----
const open = safely(async (id, again) => {
  app.waiting = [];
  if (!again) { app.opened.clear(); app.files = []; drawFiles(); }
  try {
    const c = await get("session", { id });
    app.chat = c; app.events = c.events; app.status = c.status; app.nodes = [];
    if (!again) app.shown = app.events.findLast(e => e.k === "tool" && e.name === "show" && e.state === "ok")?.args.path || "";
    $("flow").replaceChildren();
    app.events.forEach((_, i) => put(i));
    for (const d of app.waiting) take(d);
  } finally { app.waiting = null; }
  $("title").textContent = app.chat.title || "New conversation";
  $("folder").hidden = false; $("folder").textContent = last(app.chat.folder); $("folder").title = `${app.chat.folder}\nOpen in Explorer`;
  $("composer").hidden = false;
  document.body.classList.remove("show-list");
  drawList(); drawStatus(); drawPanel(); toEnd();
  if (!again) $("text").focus();
});
function start() {
  app.chat = null; app.events = []; app.status = null; app.waiting = null;
  $("title").textContent = ""; $("folder").hidden = true; $("composer").hidden = true; $("strip").hidden = true; $("down").hidden = true;
  const begin = safely(async folder => { const { id } = await post("new", { folder }); await open(id); });
  $("flow").replaceChildren(el("div", { className: "start" },
    el("h2", { textContent: "Which folder should Muse work in?" }),
    el("p", { textContent: "Muse reads and changes files there. Anything outside of it, or anything risky, needs your OK first." }),
    el("button", { className: "main", textContent: "Choose a folder…", onclick: safely(async () => { const { folder } = await post("pick"); if (folder) await begin(folder); }) }),
    el("div", { className: "folders" }, app.state.folders.slice(0, 6).map(f => el("button", { title: f, onclick: () => begin(f) }, last(f), el("small", { textContent: f }))))));
  drawList(); drawPanel();
}

// ---- events ----
const waits = new Set();
function later(i) {
  if (!waits.size) requestAnimationFrame(() => { const stick = atEnd(); for (const n of waits) put(n); waits.clear(); if (stick) toEnd(); });
  waits.add(i);
}
function put(i) {
  const e = app.events[i];
  if (!e) return;
  const node = (draw[e.k] || (() => el("div")))(e, i), old = app.nodes[i];
  app.nodes[i] = node;
  if (old) { const at = old.querySelector?.("pre, .live")?.scrollTop; old.replaceWith(node); if (at) { const p = node.querySelector("pre"); if (p) p.scrollTop = at; } }
  else $("flow").append(node);
}
function fold(key, className, head, body, openNow) {
  const d = el("details", { className, open: app.opened.has(key) || !!openNow }, head, d_body());
  function d_body() { return app.opened.has(key) || openNow ? body() : ""; }
  d.addEventListener("toggle", () => {
    if (d.open && !app.opened.has(key) && !openNow) { app.opened.add(key); d.append(body()); }
    else if (!d.open) { app.opened.delete(key); [...d.children].slice(1).forEach(x => x.remove()); }
  });
  return d;
}
const basis = e => { const b = e.basis; if (!b) return ""; const parts = [b.read && `looked ${b.read === 1 ? "once" : `${b.read} times`}`, b.web && `${b.web} web ${b.web === 1 ? "lookup" : "lookups"}`, b.ran && `ran ${b.ran === 1 ? "1 program" : `${b.ran} programs`}`].filter(Boolean); return parts.length ? `. Based on: ${parts.join(", ")}` : e.seconds > 15 ? ". From memory: nothing was looked up or run" : ""; };
const when = s => s < 60 ? `${Math.round(s)} s` : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`;
const lines = (text, mark) => text.split("\n").map(l => `${mark} ${l}`).join("\n");
function diffBlock(rows) {
  return el("div", { className: "rows" }, rows.map(r => el("div", { className: r[0] === "+" ? "plus" : r[0] === "-" ? "minus" : r[0] === "@" ? "at" : "", textContent: r || " " })));
}
function details(e) {
  const a = e.args || {}, box = el("div");
  if (e.name === "bash" || e.name === "shell") box.append(el("pre", {}, code(a.command || "", "bash")));
  else if (e.name === "edit") box.append(diffBlock([...lines(a.old ?? a.old_string ?? "", "-").split("\n"), ...lines(a.new ?? a.new_string ?? "", "+").split("\n")]));
  else if (e.name === "write") box.append(el("pre", {}, code(a.content || "", String(a.path || "").split(".").pop())));
  else if (Object.keys(a).length && e.name !== "read" && e.name !== "plan") box.append(el("pre", { textContent: Object.entries(a).map(([k, v]) => `${k}: ${typeof v === "string" ? v : JSON.stringify(v, null, 1)}`).join("\n") }));
  if (e.out) box.append(el("pre", { textContent: e.out }));
  return box;
}
// Only how long the answer has stood: the first answer a small model was 99% sure of was right in 65% of the cases, one that had stood for 12 looks in 98% (29 December)
const stood = l => l.same ? `the same ${l.same + 1} times in a row` : "new, may still change";
const peek = looks => {  // what Muse would answer now, while it is still thinking
  const l = looks[looks.length - 1], part = x => { const i = el("i", { title: `After ${x.n.toLocaleString()} words: ${x.line} (${stood(x)})` }); i.style.height = `${Math.min(100, 20 * (x.same + 1))}%`; return i; };
  return el("div", { className: "peek" }, el("span", { className: "dial" }, looks.slice(-16).map(part)), el("span", {}, "Would answer now: ", el("b", { textContent: l.line }), " ", el("small", { textContent: stood(l) })),
    el("button", { className: "quiet", textContent: "Answer now", title: "Muse stops thinking and answers with what it has", onclick: () => safely(post)("enough", { id: app.chat.id }) }));
};
const draw = {
  user: e => el("div", { className: "user" }, e.text, e.via && el("span", { className: "files", textContent: "From your phone" }), e.files?.length ? el("span", { className: "files", textContent: `Attached: ${e.files.join(", ")}` }) : "",
    e.undo !== undefined && app.status?.changed.length ? el("button", { textContent: "Undo from here", title: "Take back every file change Muse made since this message", onclick: safely(async () => { if (confirm("Take back every file change Muse made since this message?")) { await post("undo", { id: app.chat.id, to: e.undo }); drawPanel(); } }) }) : ""),
  text: e => el("div", { className: "text" }, markdown(e.text), !e.open && e.text.length > 200 ? el("button", { className: "quiet copy", textContent: "Copy", title: "Copy this text", onclick: safely(async x => { await navigator.clipboard.writeText(e.text); x.target.textContent = "Copied"; }) }) : ""),
  think: (e, i) => {
    if (e.open) { const tail = e.text.split("\n").filter(Boolean).slice(-3).join("\n"); return el("div", { className: "think" }, el("div", { className: "live", textContent: tail.slice(-400) }), e.looks && peek(e.looks)); }
    return e.text.trim() ? fold(`t${i}`, "think", el("summary", { textContent: e.text.trim().replace(/\s+/g, " ").slice(0, 160), title: "Muse's thoughts" }), () => el("div", {}, e.looks && el("ol", { className: "looks" }, e.looks.map(l => el("li", {}, el("small", { textContent: `After ${l.n.toLocaleString()} words` }), " ", l.line, " ", el("small", { textContent: stood(l) })))), e.text.trim())) : el("div");
  },
  tool: e => {
    const a = e.args || {}, what = String(a.command || a.path || a.query || a.pattern || a.name || a.question || a.text || (e.name === "plan" ? `${a.done ?? 0} done` : "") || (a.tasks ? `${a.tasks.length} jobs` : a.files?.length ? `${a.files.length} files` : "")).trim().split("\n")[0];
    const head = el("summary", {}, el("b", { className: e.state === "running" ? "running" : e.state === "failed" ? "failed" : "", textContent: names[e.name] || e.name }), el("code", { textContent: what }), el("span", { textContent: e.state === "running" ? "…" : e.state === "stopped" ? "stopped" : e.seconds >= 1 ? when(e.seconds) : e.state === "failed" ? "failed" : "" }));
    const card = fold(e.id, "tool", head, () => details(e));
    return e.subs ? el("div", {}, card, el("div", { className: "sub" }, e.subs.map(s => el("div", {}, el("i", { className: `dot ${s.state === "running" ? "working" : s.state === "ok" ? "ready" : "needs"}` }), el("span", { textContent: s.task, title: s.task }), el("small", { textContent: s.last.slice(0, 70) }))))) : card;
  },
  ask: e => {
    if (e.state !== "running") return el("div", { className: "ask old", textContent: `${{ yes: "You allowed", always: "You always allow", no: "Not allowed", stopped: "Not answered" }[e.state]}: Muse ${e.reason}` });
    const send = value => safely(post)("answer", { id: app.chat.id, ask: e.id, value });
    return el("div", { className: "ask" }, el("b", { textContent: `Muse wants to do something that ${e.reason}:` }), el("pre", { textContent: e.detail }),
      el("div", { className: "buttons" }, el("button", { className: "main", textContent: "Allow once", onclick: () => send("yes") }), el("button", { textContent: "Don't allow", onclick: () => send("no") }), el("button", { className: "quiet", textContent: "Always allow this kind here", onclick: () => send("always") })));
  },
  question: e => {
    if (e.state !== "running") return el("div", { className: "ask old", textContent: `${e.text}  ${e.answer ? `You: ${e.answer}` : "(not answered)"}` });
    const send = value => value && safely(post)("answer", { id: app.chat.id, ask: e.id, value }), own = el("input", { placeholder: "Or write your own answer", onkeydown: x => { if (x.key === "Enter") { x.preventDefault(); send(own.value.trim()); } } });
    return el("div", { className: "ask" }, markdown(e.text), el("div", { className: "buttons" }, (e.options || []).map(o => el("button", { textContent: o, onclick: () => send(o) })), own));
  },
  note: e => el("div", { className: "note", textContent: e.text }),
  error: e => el("div", { className: "error", textContent: e.text }),
  done: (e, i) => el("div", {}, e.note ? el("div", { className: "error", textContent: e.note }) : "", el("div", { className: "done" }, e.how === "stopped" ? "Stopped" : `Finished in ${when(e.seconds)}${e.speed ? `, ${e.speed} tokens/s` : ""}${basis(e)}`,
    e.how === "done" && i === app.events.length - 1 && e.seconds > 5 && app.state.engine.lanes > 1 ? el("button", { className: "quiet", textContent: "Check this answer", title: "A second Muse does the same job without knowing this answer; contradictions are looked up", onclick: () => safely(post)("shift", { do: "check", id: app.chat.id }) }) : "")),
  twin: e => {
    const p = e.points || [], n = p.length, time = e.seconds ? ` (${when(e.seconds)})` : "", say = text => safely(post)("send", { id: app.chat.id, text, files: [] });
    const row = x => el("li", {}, el("b", { textContent: x.what }), el("div", { textContent: `This answer: ${x.said}` }), el("div", { textContent: `Second Muse: ${x.other}` }), el("small", { textContent: { said: "This answer is right. ", other: "The second Muse is right. ", neither: "Both are wrong. ", open: "Could not be proven. " }[x.verdict] + (x.why || "") }));
    if (e.state === "running") return el("div", { className: "twin" }, el("i", { className: "dot working" }), "A second Muse is doing the same job without knowing this answer");
    if (e.state === "same") return el("div", { className: "twin good", title: e.how || "" }, `✓ A second Muse, working alone, came to the same result${time}`);
    if (e.state === "kept") return el("details", { className: "twin good" }, el("summary", { textContent: `✓ A second Muse disagreed on ${n === 1 ? "one point" : `${n} points`}; looked up, this answer stands${time}` }), el("ul", {}, p.map(row)));
    if (e.state === "fixed") { const bad = p.filter(x => x.verdict === "other" || x.verdict === "neither"), rest = p.filter(x => !bad.includes(x));
      return el("div", { className: "ask twin-box" }, el("b", { textContent: `Correction${time}` }), el("ul", {}, bad.map(row)), rest.length ? el("details", {}, el("summary", { textContent: "Other points" }), el("ul", {}, rest.map(row))) : "", el("div", { className: "buttons" }, el("button", { className: "main", textContent: "Let Muse correct it", onclick: () => say("Correct your last answer or your changes according to the second look.") }))); }
    if (e.state === "open") return el("div", { className: "ask twin-box" }, el("b", { textContent: `Two results, and neither could be proven${time}. Which one do you want?` }), p.filter(x => x.verdict === "open").map(x => el("div", {}, el("p", {}, x.what, x.why ? el("small", { textContent: x.why }) : ""), el("div", { className: "buttons" }, [x.said, x.other].map(o => el("button", { textContent: o, onclick: () => say(`About "${x.what}": ${o}. Go by that.`) }))))));
    return el("div");
  },
};

// ---- status ----
function drawStatus() {
  const s = app.status, busy = s.state !== "idle", need = busy && s.activity === "waiting for you";
  $("activity").textContent = busy ? `${s.activity || "working"}${/for you$/.test(s.activity) ? "" : "…"}` : "";
  $("stop").hidden = !busy; $("send").textContent = busy ? "Add" : "Send";
  $("text").placeholder = busy ? "Add something while Muse works" : "What should Muse do?  @ names a file, / a saved instruction";
  $("mode").value = s.mode; $("think").value = s.think; $("mode").title = app.state.modes[s.mode];
  const part = s.speed.used / s.context; $("meter").hidden = !s.speed.used; $("meter").title = `${s.speed.used.toLocaleString()} of ${s.context.toLocaleString()} tokens of memory used. Muse shortens the conversation by itself before it is full.`;
  $("meter").firstElementChild.style.width = `${Math.min(100, part * 100)}%`;
  $("speed").textContent = s.speed.now ? `${s.speed.now} tokens/s` : "";
  const p = s.plan; $("strip").hidden = !(p.steps.length && busy && p.done < p.steps.length);
  $("strip").replaceChildren(`Step ${Math.min(p.done + 1, p.steps.length)} of ${p.steps.length}: `, el("b", { textContent: p.steps[p.done] || "" }));
  document.title = need ? "● Muse needs you" : busy ? "Muse is working" : app.chat?.title ? `${app.chat.title} – Muse` : "Muse";
  $("title").textContent = app.state.sessions.find(x => x.id === app.chat.id)?.title || app.events.find(e => e.k === "user")?.text.slice(0, 70) || "New conversation";
  if (!$("panel").hidden && ["plan", "programs"].includes(app.tab)) drawPanel();
  document.querySelector('[data-tab="changes"]').textContent = s.changed.length ? `Changes (${s.changed.length})` : "Changes";
}

// ---- side panel ----
const empty = textContent => el("p", { className: "empty", textContent });
const drawPanel = safely(async () => {
  if ($("panel").hidden) return;
  for (const b of document.querySelectorAll("[data-tab]")) b.setAttribute("aria-selected", b.dataset.tab === app.tab);
  const body = $("panel-body"), id = app.chat?.id, tab = app.tab, set = (...x) => { if (app.tab === tab && app.chat?.id === id) body.replaceChildren(...x); };
  body.classList.toggle("full", tab === "preview" && !!app.shown);
  if (!id) return set(empty("Open a conversation first."));
  if (tab === "plan") {
    const p = app.status.plan;
    set(p.steps.length ? el("ol", { className: "steps" }, p.steps.map((s, i) => el("li", { className: i < p.done ? "is-done" : i === p.done ? "is-now" : "", textContent: s }))) : empty("For longer jobs Muse writes its steps here."));
  } else if (tab === "changes") {
    const d = await get("diffs", { id });
    set(...d.length ? d.map(f => el("div", { className: "diff" }, el("h3", {}, el("button", { textContent: f.path, title: "Show the file", onclick: () => { app.shown = f.path; showTab("preview"); } }), el("span", { className: "plus-n", textContent: `+${f.plus}` }), el("span", { className: "minus-n", textContent: `−${f.minus}` }), f.state !== "changed" ? el("span", { className: "empty", textContent: f.state }) : ""), diffBlock(f.rows))) : [empty("Files that Muse edits show up here with every changed line. Changes made by its own programs are not listed.")]);
  } else if (tab === "preview") {
    if (!app.shown) return set(empty("Web pages, pictures and files that Muse opens for you appear here."));
    const path = app.shown, url = `/preview/${app.chat.preview}/${path.split("/").map(encodeURIComponent).join("/")}`, bar = el("div", { className: "bar" }, el("code", { textContent: path }), el("span", { className: "grow" }), el("button", { className: "quiet", textContent: "Reload", onclick: drawPanel }));
    if (/\.(html?|svg|png|jpe?g|gif|webp|pdf)$/i.test(path)) { const f = el("iframe", { src: `${url}?${Date.now()}`, title: path }); f.setAttribute("sandbox", "allow-scripts allow-forms allow-modals"); return set(bar, f); }
    const v = await get("view", { id, path }), inside = el("div", { className: "text" });
    inside.style.cssText = "padding:12px 16px;overflow:auto;margin:0";
    inside.append(/\.md$/i.test(path) ? markdown(v.text) : el("pre", {}, code(v.text, path.split(".").pop())));
    set(bar, inside);
  } else if (tab === "programs") {
    const jobs = app.status.jobs;
    set(...jobs.length ? await Promise.all(jobs.map(async j => el("div", { className: "diff" }, el("h3", {}, el("code", { textContent: j.command }), el("span", { className: "grow" }), j.active ? el("button", { textContent: "Stop", onclick: () => safely(post)("job_stop", { id, n: j.n }) }) : el("span", { className: "empty", textContent: "ended" })), el("pre", { className: "rows", textContent: (await get("job", { id, n: j.n })).text || "no output yet" })))) : [empty("Servers and other programs that Muse leaves running are listed here, so you can read their output or stop them.")]);
  } else if (tab === "memory") {
    const m = await get("memory", { id });
    const look = el("button", { textContent: m.text ? "Look at the folder again" : "Let Muse get to know this folder", title: "A second Muse reads the folder and writes notes. It changes nothing.", onclick: () => safely(post)("shift", { do: "look", id }) });
    set(m.text ? el("div", { className: "text" }, el("pre", { textContent: m.text }), look, " ", el("button", { textContent: "Forget all of this", onclick: safely(async () => { if (confirm("Delete what Muse remembered for this folder and for every folder?")) { await post("forget", { id }); drawPanel(); } }) })) : empty("What Muse should remember for later conversations is kept here. Tell it, for example: “Remember that I use tabs.”"), m.text ? "" : el("div", { className: "text" }, look));
  }
});
function showTab(t) { app.tab = t; $("panel").hidden = false; document.body.classList.add("with-panel"); drawPanel(); }
function togglePanel() { const hide = !$("panel").hidden; $("panel").hidden = hide; document.body.classList.toggle("with-panel", !hide); drawPanel(); }
function toggleList() { const small = matchMedia("(max-width: 760px)").matches; document.body.classList.toggle(small ? "show-list" : "narrow-list"); $("unhide").hidden = !document.body.classList.contains("narrow-list"); }

// ---- scrolling ----
const talk = $("talk"), atEnd = () => talk.scrollHeight - talk.scrollTop - talk.clientHeight < 90, toEnd = () => { talk.scrollTop = talk.scrollHeight; $("down").hidden = true; };
talk.addEventListener("scroll", () => { $("down").hidden = atEnd() || !app.chat; });
$("down").onclick = toEnd;

// ---- writing ----
const box = $("text");
const grow = () => { box.style.height = "auto"; box.style.height = `${box.scrollHeight}px`; };
const send = safely(async () => {
  const text = box.value.trim(), files = app.files.map(f => f.path);
  if (!text && !files.length) return;
  box.value = ""; app.files = []; grow(); drawFiles(); closePopup();
  try { await post("send", { id: app.chat.id, text, files }); toEnd(); } catch (e) { box.value = text; grow(); throw e; }
});
$("composer").onsubmit = e => { e.preventDefault(); send(); };
$("stop").onclick = () => safely(post)("stop", { id: app.chat.id });
$("mode").onchange = e => safely(post)("set", { id: app.chat.id, mode: e.target.value });
$("think").onchange = e => safely(post)("set", { id: app.chat.id, think: e.target.value });

let picks = [], at = 0;
function closePopup() { $("popup").hidden = true; picks = []; }
const suggest = safely(async () => {
  const before = box.value.slice(0, box.selectionStart), m = before.match(/(^|\s)@([^\s@]*)$/), c = before.match(/^\/([\w-]*)$/);
  if (!m && !c) return closePopup();
  picks = c ? app.state.commands.filter(x => x.name.startsWith(c[1].toLowerCase())).map(x => ({ label: `/${x.name}`, about: x.about, put: `/${x.name} `, cut: before.length })) : (await get("files", { id: app.chat.id, q: m[2] })).map(f => ({ label: f, put: `${f} `, cut: m[2].length + 1 }));
  if (box.value.slice(0, box.selectionStart) !== before) return;
  at = 0; drawPopup();
});
function drawPopup() {
  $("popup").hidden = !picks.length;
  $("popup").replaceChildren(...picks.map((p, i) => { const b = el("button", { type: "button", role: "option", onmousedown: e => { e.preventDefault(); choose(i); } }, p.label, p.about ? el("small", { textContent: p.about }) : ""); b.setAttribute("aria-selected", i === at); return b; }));
}
function choose(i) { const p = picks[i], n = box.selectionStart; box.setRangeText(p.put, n - p.cut, n, "end"); closePopup(); grow(); }
box.addEventListener("input", () => { grow(); suggest(); });
box.addEventListener("blur", closePopup);
box.addEventListener("keydown", e => {
  if (picks.length) {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); at = (at + (e.key === "ArrowDown" ? 1 : picks.length - 1)) % picks.length; return drawPopup(); }
    if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); return choose(at); }
    if (e.key === "Escape") { e.stopPropagation(); return closePopup(); }
  }
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); }
});

// ---- files ----
function drawFiles() { $("attached").replaceChildren(...app.files.map((f, i) => el("button", { type: "button", textContent: `${f.name} ×`, title: "Remove", onclick: () => { app.files.splice(i, 1); drawFiles(); } }))); }
const attach = safely(async list => {
  for (const f of list) {
    if (f.size > 100e6) throw new Error(`${f.name} is larger than 100 MB.`);
    const r = await fetch(`/api/upload?${new URLSearchParams({ id: app.chat.id, name: f.name || "picture.png" })}`, { method: "POST", body: f }), d = await r.json();
    if (!r.ok) throw new Error(d.error);
    app.files.push(d); drawFiles();
  }
});
$("attach").onclick = () => $("file").click();
$("file").onchange = async e => { await attach([...e.target.files]); e.target.value = ""; };
box.addEventListener("paste", e => { if (e.clipboardData.files.length) { e.preventDefault(); attach([...e.clipboardData.files]); } });
addEventListener("dragover", e => { e.preventDefault(); if (app.chat) document.body.classList.add("drop"); });
addEventListener("dragleave", e => { if (!e.relatedTarget) document.body.classList.remove("drop"); });
addEventListener("drop", e => { e.preventDefault(); document.body.classList.remove("drop"); if (app.chat) attach([...e.dataTransfer.files]); });

// ---- buttons and keys ----
$("new").onclick = () => start();
$("folder").onclick = () => safely(post)("open", { id: app.chat.id });
$("hide").onclick = $("unhide").onclick = toggleList;
$("panel-toggle").onclick = $("panel-close").onclick = togglePanel;
$("strip").onclick = () => showTab("plan");
for (const b of document.querySelectorAll("[data-tab]")) b.onclick = () => showTab(b.dataset.tab);
let findTimer;
$("find").oninput = () => { clearTimeout(findTimer); findTimer = setTimeout(safely(async () => { const q = $("find").value.trim(); drawList(q ? await get("find", { q }) : undefined); }), 200); };
addEventListener("keydown", e => {
  if (e.key === "Escape" && !$("phone-box").open && app.status && app.status.state !== "idle") { e.preventDefault(); $("stop").click(); }
  if (!e.ctrlKey || e.shiftKey || e.altKey) return;
  const act = { b: toggleList, j: togglePanel, k: () => { document.body.classList.remove("narrow-list"); $("unhide").hidden = true; $("find").focus(); } }[e.key.toLowerCase()];
  if (act) { e.preventDefault(); act(); }
});
listen();
