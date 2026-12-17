"""
tamil.py - the Tamil passes, shared by humanize.py and detect.py.

Two things, kept apart on purpose:

  spoken()   formal written Tamil -> everyday spoken Tamil
             ("இருக்கிறது" -> "இருக்கு", "நீங்கள்" -> "நீங்க").
             Only when asked for, with --tamil-spoken: a news post or an
             official notice can be meant to stay formal.
  flags()    Tamil slop and structural tells. Always reported, never
             rewritten, same as the English ones.

Tamil glues endings onto words and its vowel signs are not \\w, so \\b does
not find Tamil word edges. The boundaries here are "not a Tamil character".
"""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
LEX_TA = os.path.join(HERE, "slop_ta.json")
TA = "\u0B80-\u0BFF"
TA_WORD = re.compile(f"[{TA}]+")
START = f"(?<![{TA}])"
END = f"(?![{TA}])"


def load(path=LEX_TA):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def share(text):
    """Share of words written in Tamil script."""
    ta = len(TA_WORD.findall(text))
    latin = len(re.findall(r"[A-Za-z']+", text))
    return ta / max(ta + latin, 1)


def _word(find):
    return re.compile(START + re.escape(find).replace(r"\ ", r"\s+") + END)


def formal_hits(text, lex):
    """How many formal forms that have a spoken equivalent are in the text."""
    return sum(h["count"] for h in spoken(text, lex)[1])


def spoken(text, lex):
    """Rewrite formal forms. Whole words first, longest first, then endings."""
    hits = []
    for e in sorted(lex["spoken"], key=lambda e: -len(e["find"])):
        pat = _word(e["find"])
        n = len(pat.findall(text))
        if n:
            hits.append({"find": e["find"], "replace": e["replace"], "count": n,
                         "family": "tamil-spoken"})
            text = pat.sub(e["replace"], text)
    for e in sorted(lex["suffixes"], key=lambda e: -len(e["find"])):
        pat = re.compile(f"(?<=[{TA}])" + re.escape(e["find"]) + END)
        n = len(pat.findall(text))
        if n:
            hits.append({"find": "-" + e["find"], "replace": "-" + e["replace"], "count": n,
                         "family": "tamil-spoken"})
            text = pat.sub(e["replace"], text)
    return text, hits


def flags(text, lex):
    out = []
    for e in lex["slop"]:
        n = len(re.compile(re.escape(e["find"]).replace(r"\ ", r"\s+")).findall(text))
        if n:
            out.append({"name": f"Tamil stock phrase: {e['find']}", "count": n, "fix": e["note"]})
    for s in lex["structures"]:
        n = len(re.findall(s["regex"], text))
        if n:
            out.append({"name": s["name"], "count": n, "fix": s["fix"]})
    return out


def slop_hits(text, lex):
    return sum(len(re.findall(re.escape(e["find"]).replace(r"\ ", r"\s+"), text))
               for e in lex["slop"])


def structure_hits(text, lex):
    return sum(len(re.findall(s["regex"], text)) for s in lex["structures"])
