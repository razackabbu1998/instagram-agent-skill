#!/usr/bin/env python3
"""
langsort.py - sort comments or DMs by what they need and which language to
answer in: Tamil script, Tanglish (Tamil in English letters), English, or a mix.

The rule it is built on: answer in the language they wrote in. Someone who
wrote "room irukka bro?" does not want "Thank you for your enquiry".

Buckets, in the order to answer them:

  KEYWORD    the word the post asked for (--keyword)
  COMPLAINT  something went wrong. Answer first, in public, calmly: an
             unanswered complaint under a post costs you the next ten leads
  LEAD       a booking or buying question: room, rate, dates, "evlo", "கிடைக்குமா"
  QUESTION   timings, how to reach, "enga irukku", "எப்போ"
  SUBSTANCE  a long comment that adds something
  SUPPORT    "semma", "super", "அருமை", emoji
  NOISE      spam, promotions, follow-for-follow

Heuristics on words, not understanding. It sorts; you (or Claude) still read
each one before answering.

Input: one comment per line. A handle at the start is kept:
    @priya: room irukka 25th ku?
    @kumar - எவ்வளவு ரேட்?
    super place 😍

Usage
  python3 langsort.py comments.txt
  python3 langsort.py comments.txt --keyword GUIDE
  pbpaste | python3 langsort.py -
  python3 langsort.py comments.txt --json
"""

import argparse
import json
import re
import sys

TA_CHAR = re.compile(r"[\u0B80-\u0BFF]")
TA_WORD = re.compile(r"[\u0B80-\u0BFF]+")
LATIN_WORD = re.compile(r"[A-Za-z']+")
HANDLE = re.compile(r"^\s*(@[\w.]+)\s*[:\-–]?\s*")
EMOJI = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")

# Common Tanglish words and endings. Starter list: add the ones your followers use.
TANGLISH = {
    "irukka", "iruka", "irukku", "iruku", "illa", "illai", "enna", "ena", "evlo", "evalo",
    "evvalavu", "eppadi", "epdi", "enga", "eppo", "epo", "yaaru", "yaru", "edhu", "venum",
    "venuma", "vendam", "romba", "rombo", "nalla", "nallaa", "semma", "sema", "vera",
    "pannunga", "panunga", "sollunga", "solunga", "kidaikuma", "kedaikuma", "varalama",
    "mudiyuma", "kandippa", "seri", "sari", "thaan", "dhaan", "tha", "naan", "neenga",
    "unga", "enga", "nandri", "anna", "akka", "thambi", "machan", "macha", "da", "di",
    "inniku", "inniki", "naalaiku", "naalai", "aagum", "aaguma", "irundhu", "pakkam",
    "pakkathula", "kitta", "theriyuma", "theriyum", "podunga", "vaanga",
    "vanga", "ponga", "poonga", "mattum", "ellam", "konjam", "kammi", "adhigam",
    # particles often written as separate words: "25th ku", "stand la", "clear ah"
    "ku", "kku", "la", "ah", "nu", "pa",
    "irundhuchu", "irundhudhu", "aachu", "ponom", "vandhom", "varanum", "poganum",
    "poradhu", "varuvom", "pogalam", "varalaama", "solreenga", "theriyala",
}
TANGLISH_END = re.compile(r"[a-z]{2,}(?:-?(?:la|ku|kku|nga|ngala|ah|aa|va|ma|thaan|dhaan))$")

LEAD = [r"\brooms?\b", r"\bstay\b", r"\bbook(?:ing)?\b", r"\bavailab", r"\brate[s]?\b",
        r"\bprice\b", r"\btariff\b", r"\bcost\b", r"\bhow much\b", r"\bcharges?\b",
        r"\bcheck[- ]?in\b", r"\bcheck[- ]?out\b", r"\bpackage\b", r"\bfor \d+ (?:people|persons|pax|adults)\b",
        r"\bevlo\b", r"\bevalo\b", r"\bevvalavu\b", r"\bkidaikuma\b", r"\bkedaikuma\b",
        r"\bfree[- ]?(?:ah|aa|a)\b", r"\bdates?\b", r"\bdm (?:me|price|details)\b",
        r"\bdetails\b", r"\bcontact\b", r"\bnumber\b", r"\bwhatsapp\b"]
LEAD_TA = ["எவ்வளவு", "ரூம்", "அறை", "புக்", "கிடைக்குமா", "ரேட்", "விலை", "கட்டணம்",
           "தங்க", "செக் இன்", "நம்பர்", "தொடர்பு"]
COMPLAINT = [r"\bbad\b", r"\bworst\b", r"\bwaste\b", r"\bmosam\b", r"\bmoasam\b",
             r"\bdirty\b", r"\bscam\b", r"\bcheat", r"\brefund\b", r"\bproblem\b",
             r"\bnot (?:good|clean|working)\b", r"\brude\b", r"\bdisappoint", r"\bpoor\b",
             r"\bnever (?:again|coming)\b", r"\bfake\b"]
COMPLAINT_TA = ["மோசம்", "குப்பை", "ஏமாற்", "அழுக்கு", "பிரச்சனை", "வேஸ்ட்", "ரீஃபண்ட்"]
QUESTION = [r"\?", r"\b(?:what|when|where|how|which|who|is there|can i|can we|do you)\b",
            r"\b(?:enna|ena|eppadi|epdi|enga|eppo|epo|yaaru|edhu|theriyuma)\b",
            r"\b\w+(?:ka|kka|ma|la)\?", r"\birukka\b", r"\bmudiyuma\b", r"\bvaralama\b"]
QUESTION_TA = ["என்ன", "எப்படி", "எங்க", "எங்கே", "எப்போ", "எப்போது", "யார்", "எது", "ா?",
               "மா?", "தெரியுமா"]
SUPPORT = [r"\bsuper\b", r"\bsemma\b", r"\bsema\b", r"\bvera level\b", r"\bnice\b",
           r"\bawesome\b", r"\bbeautiful\b", r"\blove\b", r"\bwow\b", r"\bthanks?\b",
           r"\bthank you\b", r"\bnandri\b", r"\bmass\b", r"\bgood\b", r"\bkalakkal\b"]
SUPPORT_TA = ["அருமை", "சூப்பர்", "அழகு", "நன்றி", "செம்ம", "செம", "கலக்கல்"]
NOISE = [r"https?://", r"\bcheck my (?:page|profile|bio)\b", r"\bfollow (?:back|me)\b",
         r"\bf4f\b", r"\bl4l\b", r"\bpromot", r"\bcollab\?? dm\b", r"\bdm (?:for|to) (?:promo|collab)",
         r"\bcrypto\b", r"\bearn \$?\d", r"\binvest"]

REPLY_IN = {
    "TAMIL": "reply in Tamil script, spoken Tamil",
    "TANGLISH": "reply in Tanglish, the way they wrote it",
    "ENGLISH": "reply in English",
    "MIXED": "reply in the same Tamil-English mix",
    "EMOJI": "a like, or an emoji back",
}
ORDER = ["KEYWORD", "COMPLAINT", "LEAD", "QUESTION", "SUBSTANCE", "SUPPORT", "NOISE"]
WHAT = {
    "KEYWORD": "send what the post promised, by hand or your approved tool",
    "LEAD": "answer in public, then one line offering details in DM. Never quote a price "
            "or say a room is free unless you have checked: {{price}}, {{available?}}",
    "COMPLAINT": "answer first, publicly and calmly: sorry, it should not have happened, "
                 "DM us the details. Never argue, never reply twice",
    "QUESTION": "answer it fully in the reply. Asked often? Make it a Reel (formula #16)",
    "SUBSTANCE": "the longest reply on the thread",
    "SUPPORT": "a like, and 3 to 8 words at most",
    "NOISE": "nothing. Hide it if it is spam",
}


def language(text):
    ta = len(TA_WORD.findall(text))
    latin = [w.lower() for w in LATIN_WORD.findall(text)]
    tanglish = sum(1 for w in latin if w in TANGLISH or TANGLISH_END.fullmatch(w))
    if not ta and not latin:
        return "EMOJI"
    if ta and not latin:
        return "TAMIL"
    if ta:
        return "MIXED" if latin else "TAMIL"
    if tanglish >= 2 or (tanglish and tanglish / len(latin) >= 0.25):
        return "TANGLISH"
    return "ENGLISH"


def _hit(text, patterns, stems):
    low = text.lower()
    return any(re.search(p, low) for p in patterns) or any(s in text for s in stems)


def bucket(text, keyword=None):
    if keyword and re.search(r"(?i)(?<![\w])" + re.escape(keyword) + r"(?![\w])", text):
        return "KEYWORD"
    if _hit(text, NOISE, []):
        return "NOISE"
    if _hit(text, COMPLAINT, COMPLAINT_TA):
        return "COMPLAINT"
    if _hit(text, LEAD, LEAD_TA):
        return "LEAD"
    if _hit(text, QUESTION, QUESTION_TA):
        return "QUESTION"
    words = len(LATIN_WORD.findall(text)) + len(TA_WORD.findall(text))
    if words >= 15:
        return "SUBSTANCE"
    if _hit(text, SUPPORT, SUPPORT_TA) or (EMOJI.search(text) and words <= 4) or words <= 3:
        return "SUPPORT"
    return "SUBSTANCE"


def parse(raw):
    items = []
    for line in raw.splitlines():
        if not line.strip():
            continue
        m = HANDLE.match(line)
        handle = m.group(1) if m else ""
        text = line[m.end():].strip() if m else line.strip()
        items.append({"handle": handle, "text": text})
    return items


def analyse(raw, keyword=None):
    items = parse(raw)
    for it in items:
        it["lang"] = language(it["text"])
        it["bucket"] = bucket(it["text"], keyword)
        it["reply_in"] = REPLY_IN[it["lang"]]
    items.sort(key=lambda i: ORDER.index(i["bucket"]))
    counts = {b: sum(1 for i in items if i["bucket"] == b) for b in ORDER}
    langs = {k: sum(1 for i in items if i["lang"] == k) for k in REPLY_IN}
    return {"n": len(items), "counts": counts, "languages": langs, "items": items}


def render(a, out=sys.stdout):
    head = (f"REPLIES  ·  {a['n']} comments  ·  "
            + ", ".join(f"{n} {b}" for b, n in a["counts"].items() if n))
    print("\n" + head, file=out)
    print("  languages: " + ", ".join(f"{n} {k.lower()}" for k, n in a["languages"].items() if n),
          file=out)
    print("=" * 78, file=out)
    current = None
    for it in a["items"]:
        if it["bucket"] != current:
            current = it["bucket"]
            print(f"\n{current}  ({a['counts'][current]})  {WHAT[current]}", file=out)
        who = f"{it['handle']} " if it["handle"] else ""
        print(f"  {who}\"{it['text']}\"", file=out)
        if current not in ("NOISE",):
            print(f"      -> {it['reply_in']}", file=out)
    print("\n  Sorted by keywords, not understanding: read each before you answer.\n", file=out)


def main():
    ap = argparse.ArgumentParser(description="Sort comments by bucket and reply language.")
    ap.add_argument("input", nargs="?", default="-", help="file, one comment per line, or -")
    ap.add_argument("--keyword", help="the word the post asked people to comment")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    a = analyse(raw, args.keyword)
    if not a["n"]:
        print("no comments found", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)


if __name__ == "__main__":
    main()
