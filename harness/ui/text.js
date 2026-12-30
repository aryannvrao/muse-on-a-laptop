// Turns Muse's text into page elements. Nothing is ever inserted as HTML: text from files and web pages could contain some.
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids.flat()); return e; };

const words = {
  py: "and as assert async await break class continue def del elif else except False finally for from global if import in is lambda None nonlocal not or pass raise return True try while with yield match case self",
  js: "async await break case catch class const continue default delete do else export extends false finally for from function if import in instanceof let new null of return static super switch this throw true try typeof undefined var void while yield interface type enum implements",
  bash: "if then else elif fi for while do done case esac function in export return local",
  sql: "select from where and or not insert into values update set delete create table primary key foreign references join left right inner on group by order limit as distinct null index view with having union all exists between like",
  c: "auto bool break case catch char class const constexpr continue default delete do double else enum extern false float for goto if inline int long namespace new nullptr operator private protected public return short signed sizeof static struct switch template this throw true try typedef typename union unsigned using virtual void volatile while func fn let mut pub impl use mod trait package import interface final",
};
const same = { python: "py", pyw: "py", javascript: "js", mjs: "js", cjs: "js", jsx: "js", ts: "js", tsx: "js", typescript: "js", json: "js", sh: "bash", shell: "bash", powershell: "bash", ps1: "bash", toml: "bash", yaml: "bash", yml: "bash", cpp: "c", h: "c", hpp: "c", cs: "c", java: "c", go: "c", rs: "c", rust: "c" };

export function code(text, lang = "") {
  lang = lang.toLowerCase(); lang = same[lang] || lang;
  const known = words[lang], out = document.createDocumentFragment();
  if (!known || text.length > 60000) { out.append(text); return out; }
  const set = new Set(known.split(" ")), hash = lang === "py" || lang === "bash", low = lang === "sql";
  const rx = new RegExp([hash ? "#[^\\n]*" : low ? "--[^\\n]*" : "//[^\\n]*|/\\*[\\s\\S]*?\\*/", lang === "py" ? "\"\"\"[\\s\\S]*?\"\"\"|'''[\\s\\S]*?'''" : null, "\"(?:\\\\.|[^\"\\\\\\n])*\"|'(?:\\\\.|[^'\\\\\\n])*'" + (lang === "js" ? "|`(?:\\\\.|[^`\\\\])*`" : ""), "\\b\\d[\\w.]*", "[A-Za-z_]\\w*"].filter(Boolean).map(x => `(${x})`).join("|"), "g");
  let end = 0;
  for (const m of text.matchAll(rx)) {
    const t = m[0], kind = /^["'`]/.test(t) ? "s" : (hash && t[0] === "#") || /^(\/\/|\/\*|--)/.test(t) ? "c" : /^\d/.test(t) ? "n" : set.has(low ? t.toLowerCase() : t) ? "k" : "";
    if (!kind) continue;
    out.append(text.slice(end, m.index), el("span", { className: kind, textContent: t })); end = m.index + t.length;
  }
  out.append(text.slice(end));
  return out;
}

function inline(text) {
  const out = [], rx = /(`+)([\s\S]+?)\1(?!`)|\*\*([\s\S]+?)\*\*|(?<![\w*])\*(?!\s)([^*\n]+?)\*(?!\w)|(?<!\w)_(?!\s)([^_\n]+?)_(?!\w)|~~([^~]+)~~|\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s<>()"'`]+[^\s<>()"'`.,;:!?])/g;
  let end = 0;
  for (const m of text.matchAll(rx)) {
    out.push(text.slice(end, m.index)); end = m.index + m[0].length;
    if (m[2] !== undefined) out.push(el("code", { textContent: m[2].trim() }));
    else if (m[3] !== undefined) out.push(el("strong", {}, inline(m[3])));
    else if (m[4] ?? m[5]) out.push(el("em", {}, inline(m[4] ?? m[5])));
    else if (m[6]) out.push(el("del", {}, inline(m[6])));
    else out.push(el("a", { href: m[8] || m[9], textContent: m[7] || m[9], title: m[8] || "", target: "_blank", rel: "noopener noreferrer" }));
  }
  out.push(text.slice(end));
  return out;
}

const cells = row => row.trim().replace(/^\||\|$/g, "").split(/(?<!\\)\|/).map(c => c.trim().replace(/\\\|/g, "|"));

export function markdown(text) {
  const rows = text.replace(/\r/g, "").split("\n"), out = document.createDocumentFragment();
  let i = 0;
  while (i < rows.length) {
    const r = rows[i];
    let m;
    if (!r.trim()) { i++; continue; }
    if ((m = r.match(/^(\s*)(`{3,}|~{3,})\s*([\w+-]*)/))) {
      const body = []; i++;
      while (i < rows.length && !rows[i].trim().startsWith(m[2])) body.push(rows[i++].slice(Math.min(m[1].length, rows[i - 1].length - rows[i - 1].trimStart().length)));
      i++;
      const t = body.join("\n");
      const copy = el("button", { type: "button", textContent: "Copy", onclick: async () => { await navigator.clipboard.writeText(t); copy.textContent = "Copied"; setTimeout(() => { copy.textContent = "Copy"; }, 1500); } });
      out.append(el("div", { className: "code" }, el("pre", {}, el("code", {}, code(t, m[3]))), copy));
    } else if ((m = r.match(/^(#{1,6})\s+(.*)/))) { out.append(el(m[1].length < 3 ? "h2" : m[1].length < 4 ? "h3" : "h4", {}, inline(m[2].replace(/\s#+$/, "")))); i++; }
    else if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(r)) { out.append(el("hr")); i++; }
    else if (/^\s*>/.test(r)) { const q = []; while (i < rows.length && /^\s*>/.test(rows[i])) q.push(rows[i++].replace(/^\s*> ?/, "")); out.append(el("blockquote", {}, markdown(q.join("\n")))); }
    else if (r.includes("|") && /^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/.test(rows[i + 1] || "") && rows[i + 1].includes("-")) {
      const head = cells(r), t = el("table", {}, el("thead", {}, el("tr", {}, head.map(c => el("th", {}, inline(c)))))), b = el("tbody"); i += 2;
      while (i < rows.length && rows[i].includes("|") && rows[i].trim()) b.append(el("tr", {}, cells(rows[i++]).map(c => el("td", {}, inline(c)))));
      t.append(b); out.append(el("div", { className: "table" }, t));
    } else if (/^\s*([-*+]|\d+[.)])\s+/.test(r)) { const [list, next] = listing(rows, i); out.append(list); i = next; }
    else { const p = [r]; i++; while (i < rows.length && rows[i].trim() && !/^\s*(`{3}|~{3}|#{1,6}\s|>|([-*+]|\d+[.)])\s)/.test(rows[i])) p.push(rows[i++]); out.append(el("p", {}, inline(p.join("\n")))); }
  }
  return out;
}

function listing(rows, i) {
  const indent = rows[i].match(/^\s*/)[0].length, number = /^\s*\d/.test(rows[i]), list = el(number ? "ol" : "ul");
  if (number) list.start = parseInt(rows[i], 10);
  while (i < rows.length) {
    const m = rows[i].match(/^(\s*)([-*+]|\d+[.)])\s+(.*)/);
    if (!m || m[1].length < indent || /\d/.test(m[2]) !== number) break;
    const inside = [m[3]]; i++;
    while (i < rows.length) {
      const lead = rows[i].match(/^\s*/)[0].length, blank = !rows[i].trim();
      if (blank ? !(rows[i + 1]?.trim() && rows[i + 1].match(/^\s*/)[0].length > indent) : lead <= indent) break;
      inside.push(rows[i++].slice(Math.min(lead, indent + m[2].length + 1)));
    }
    const kids = markdown(inside.join("\n")), item = el("li");
    if (kids.firstChild?.nodeName === "P") { item.append(...kids.firstChild.childNodes); kids.firstChild.remove(); }
    item.append(kids); list.append(item);
    while (i < rows.length && !rows[i].trim() && /^\s*([-*+]|\d+[.)])\s/.test(rows[i + 1] || "") && rows[i + 1].match(/^\s*/)[0].length === indent) i++;
  }
  return [list, i];
}
