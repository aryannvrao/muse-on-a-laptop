"""Say it, prove it, stop. Muse says in its own thoughts that the solution stands, on average after 42% of the thinking, and then goes on worrying (28 December, 171 practice answers: 57% of all words of right answers come after the first such sentence, middle number of paragraphs that take something back: 0).
places(text) finds the ends of such paragraphs. There a side lane writes the program at once and the machine tries it on the examples of the task: right -> done, wrong -> the thought goes on from the same word, nothing is lost. No model decides, and no training is needed."""
import re
WHOLE = r"(solution|algorithm|approach|greedy|method|formula|problem|proof|logic|recurrence|everything)"
STANDS = re.compile(rf"\b{WHOLE}\b[^.\n]{{0,50}}\b(solved|correct|stands|works?|holds|complete|done|simple|trivial|fine|valid|straightforward)\b|\b(solved|correct|works)\b[^.\n]{{0,15}}\b{WHOLE}\b|^(all good|all set|done|seems? (fine|good|correct)|looks (good|fine|correct))[.!]*$|^(implementation|let's (implement|code|write (the )?code))\b", re.I | re.M)
MATCH = re.compile(r"\bmatch(es|ed)?\b[^.\n]{0,40}(sample|expected|output|answer|example)|\bmatch(es)?[.!]*$|\b(sample|example)s?\b[^.\n]{0,30}\b(ok|matches|correct|passes)\b|✓", re.I | re.M)
DOUBT = re.compile(r"\?|\b(but|not|however|unless|if|might|maybe|wrong|fails?|is it|need to (prove|check|verify)|assume)\b", re.I)


def says(paragraph):
    """"stands" | "match" | "": only plain statements count, a sentence with a doubt in it does not."""
    for s in re.split(r"(?<=[.!?])\s+|\n", paragraph.strip()):
        if len(s) > 220 or DOUBT.search(s): continue
        if STANDS.search(s): return "stands"
        if MATCH.search(s): return "match"
    return ""


def places(text, most=4, least=3000, apart=1500):
    """Ends of paragraphs (positions in the text) after which the answer may be tried: never in the first `least` letters, never closer than `apart`."""
    out, at = [], 0
    for m in re.finditer(r"\n\s*\n", text):
        p, at = text[at:m.start()], m.end()
        if m.start() >= least and (not out or m.start() - out[-1][0] >= apart) and (k := says(p)): out.append((m.start(), k))
        if len(out) == most: break
    return out
