"""Text from PDF, Word, Excel, PowerPoint and notebook files."""
import json, re, zipfile
import xml.etree.ElementTree as ET

KINDS = {".pdf", ".docx", ".xlsx", ".pptx", ".ipynb"}
BIGGEST = 200_000_000  # unpacked bytes, against files that blow up


def text(path):
    kind = path.suffix.lower()
    if kind == ".pdf":
        return pdf(path)
    if kind == ".ipynb":
        cells = json.loads(path.read_text("utf-8")).get("cells", [])
        return "\n\n".join(f"[cell {i}, {c.get('cell_type')}]\n{''.join(c.get('source', []))}" for i, c in enumerate(cells, 1))
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > BIGGEST:
            raise ValueError("this file is too large when unpacked")
        return {".docx": word, ".xlsx": excel, ".pptx": slides}[kind](z)


def pdf(path):
    try:
        import pypdf
    except ImportError:
        raise ValueError("reading PDF files needs the Python package pypdf") from None
    pages = pypdf.PdfReader(str(path)).pages
    out = [f"[page {i} of {len(pages)}]\n{(p.extract_text() or '').strip()}" for i, p in enumerate(pages, 1)]
    if not any(re.sub(r"\[page.*?\]", "", x).strip() for x in out):
        return "[no text in this PDF; its pages are probably scanned pictures]"
    return "\n\n".join(out)


def tree(z, name):
    return ET.fromstring(z.read(name))


def tag(e):
    return e.tag.rsplit("}", 1)[-1]


def inner(e):
    return "".join(x.text or "" if tag(x) == "t" else "\t" if tag(x) == "tab" else "\n" if tag(x) == "br" else "" for x in e.iter())


def word(z):
    body, out = tree(z, "word/document.xml")[0], []
    for e in body:
        if tag(e) == "p":
            style = next((v for x in e.iter() if tag(x) == "pStyle" for v in x.attrib.values()), "")
            level = re.match(r"Heading(\d)", style)
            out.append(("#" * int(level[1]) + " " if level else "") + inner(e))
        elif tag(e) == "tbl":
            out += [" | ".join(inner(c).strip().replace("\n", " ") for c in r if tag(c) == "tc") for r in e if tag(r) == "tr"]
    return "\n".join(out)


def number(name):
    return int(re.search(r"(\d+)\.xml$", name)[1])


def slides(z):
    names = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=number)
    return "\n\n".join(f"[slide {i}]\n" + "\n".join(t for t in (inner(p).strip() for p in tree(z, n).iter() if tag(p) == "p") if t) for i, n in enumerate(names, 1))


def excel(z):
    shared = [inner(e) for e in tree(z, "xl/sharedStrings.xml")] if "xl/sharedStrings.xml" in z.namelist() else []
    ids = {e.attrib["Id"]: e.attrib["Target"] for e in tree(z, "xl/_rels/workbook.xml.rels")}
    out = []
    for s in (e for e in tree(z, "xl/workbook.xml").iter() if tag(e) == "sheet"):
        target = ids[next(v for k, v in s.attrib.items() if k.endswith("}id"))].lstrip("/")
        rows = []
        for r in (e for e in tree(z, target if target.startswith("xl/") else "xl/" + target).iter() if tag(e) == "row"):
            cells = {}
            for c in r:
                v = next((x.text or "" for x in c if tag(x) == "v"), None)
                kind = c.attrib.get("t")
                cells[column(c.attrib.get("r", "A"))] = shared[int(v)] if kind == "s" and v else inner(c) if kind == "inlineStr" else v or ""
            rows.append(",".join('"' + x.replace('"', '""') + '"' if re.search(r'[",\n]', x) else x for x in (cells.get(i, "") for i in range(max(cells, default=-1) + 1))))
        out.append(f"[sheet {s.attrib.get('name')}, {len(rows)} rows]\n" + "\n".join(rows))
    return "\n\n".join(out)


def column(ref):
    n = 0
    for ch in re.match(r"[A-Z]*", ref)[0]:
        n = n * 26 + ord(ch) - 64
    return max(n - 1, 0)
