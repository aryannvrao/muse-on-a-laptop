import re


def code_block(text):
    """The program of an answer: the last block marked as C++, otherwise the last one without a mark. The end of another block (```text) is never taken for a beginning."""
    B = re.findall(r"^[ \t]*```[ \t]*([^\s`]*)[^\n`]*\n(.*?)(?:^[ \t]*```|\Z)", text.replace("\r\n", "\n"), re.S | re.M); P = [c for l, c in B if l.lower() in ("cpp", "c++", "cc", "cxx", "c++20", "cpp20")] or [c for l, c in B if not l]
    return P[-1] if P and P[-1].strip() else None
