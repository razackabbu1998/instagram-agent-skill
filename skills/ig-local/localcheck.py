#!/usr/bin/env python3
"""
localcheck.py - is this local post a guide people will save, or an ad?

A guide answers six questions: WHAT, WHEN, WHERE, HOW (to get there), COST and
TIP. This checks for each one with plain text heuristics, counts how much of
the post is selling, and flags facts left as {{... - check}} placeholders.

With --week it reads several posts separated by a line of three dashes (---)
and checks the mix: about four guide posts to every one offer post.

Heuristics only. It reads words, not facts: it can tell you a time is missing,
not whether the time you wrote is right. Check those against the source.

Usage
  python3 localcheck.py post.txt
  python3 localcheck.py week.txt --week
  pbpaste | python3 localcheck.py -
  python3 localcheck.py post.txt --json
"""

import argparse
import json
import re
import sys

DAY = (r"\b(?:mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)(?:day)?\b|\btoday\b|\btonight\b"
       r"|\btomorrow\b|\bweekend\b|\b\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul"
       r"|aug|sep|sept|oct|nov|dec)[a-z]*\b|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct"
       r"|nov|dec)[a-z]*\s+\d{1,2}\b|\b\d{1,2}/\d{1,2}\b")
TIME = (r"\b\d{1,2}(?::\d{2})?\s?(?:am|pm)\b|\b\d{1,2}:\d{2}\b|\bsunrise\b|\bsunset\b"
        r"|\bmorning\b|\bevening\b|\bnoon\b|\bmidnight\b|\ball day\b|\b24\s?(?:hrs|hours|/7)\b")
WHERE = (r"\bnear\b|\bopposite\b|\bnext to\b|\bbehind\b|\bat the\b|\broad\b|\bstreet\b|\bst\b"
         r"|\bbeach\b|\btemple\b|\bchurch\b|\bmosque\b|\bpark\b|\bmarket\b|\bmuseum\b"
         r"|\bfort\b|\blake\b|\bgate\b|\bjunction\b|\bstation\b|\bmaps?\b|\blocation\b|📍")
HOW = (r"\bwalk\b|\bwalking\b|\bauto\b|\brickshaw\b|\btaxi\b|\bcab\b|\buber\b|\bola\b"
       r"|\bbus\b|\btrain\b|\bmetro\b|\bferry\b|\bboat\b|\bbike\b|\bscooter\b|\bdrive\b"
       r"|\bparking\b|\bpark at\b|\b\d+\s?(?:min|mins|minutes|km|kms|m)\b|\bfrom the\b|\broute\b")
COST = (r"[₹$€£]\s?\d|\b(?:rs\.?|inr)\s?\d|\b\d+\s?(?:rs|rupees|inr)\b|\bfree\b|\bentry fee\b"
        r"|\bticket[s]?\b|\bno charge\b|\bpay\b|\b\d+\s?% off\b")
TIP = (r"\btip\b|\bpro tip\b|\blocals?\b|\bavoid\b|\bgo early\b|\bbefore\b|\binstead\b"
       r"|\bcarry\b|\bdon'?t\b|\bskip\b|\bbest time\b|\bshortcut\b|\bsecret\b|\bclosed on\b"
       r"|\bcrowd\b|\bquieter\b")
PROMO = (r"\bbook now\b|\bbook today\b|\bbook your\b|\boffer\b|\bdiscount\b|\b\d+\s?% off\b"
         r"|\bdeal\b|\blimited\b|\bhurry\b|\bdm (?:us|to book)\b|\bcall us\b|\bwhatsapp us\b"
         r"|\blink in bio\b|\bour (?:rooms?|hotel|stay|package|menu|cafe|restaurant|shop|store)\b"
         r"|\bstay with us\b|\bspecial price\b|\bstarting (?:at|from)\b|\bbest price\b"
         r"|\bpackage\b|\breserve\b|\bavailability\b")
# Tamil and Tanglish. Tamil words take endings ("கடற்கரைக்கு", "மணிக்கு"), so
# Tamil stems match anywhere in a word; Tanglish matches as the start of a word.
# A starter list: add the words you actually use.
TA = {
    "WHEN": ["இன்று", "இன்னைக்கு", "நாளை", "நாளைக்கு", "மணி", "காலை", "மாலை", "இரவு",
             "சனி", "ஞாயிறு", "திங்கள்", "வெள்ளி", "வார இறுதி", "சூரிய உதய", "ஜனவரி",
             "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே ", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்",
             "அக்டோபர்", "நவம்பர்", "டிசம்பர்"],
    "WHERE": ["அருகில்", "பக்கத்தில்", "பக்கம்", "எதிரில்", "கடற்கரை", "பீச்", "கோவில்",
              "கோயில்", "சர்ச்", "தெரு", "சாலை", "ரோடு", "மார்க்கெட்", "சந்தை", "பூங்கா",
              "ஏரி", "ஸ்டேஷன்", "நிலையம்", "📍"],
    "HOW": ["நடந்து", "நடை", "பஸ்", "பேருந்து", "ஆட்டோ", "டாக்சி", "ரயில்", "டிரெயின்",
            "படகு", "பைக்", "பார்க்கிங்", "நிமிடம்", "நிமிஷம்", "கி.மீ", "கிமீ", "வழி"],
    "COST": ["இலவசம்", "ஃப்ரீ", "ரூபாய்", "ரூ.", "கட்டணம்", "டிக்கெட்", "செலவு"],
    "TIP": ["டிப்ஸ்", "டிப்", "கூட்டம்", "முன்னாடி", "தவிர்", "மறக்காம", "ரகசியம்",
            "உள்ளூர்", "லோக்கல்", "சீக்கிரம்", "மூடப்பட"],
    "PROMO": ["புக் பண்ணுங்க", "புக்கிங்", "ஆஃபர்", "தள்ளுபடி", "எங்க ரூம்", "எங்கள் ஹோட்டல்",
              "டிஎம் பண்ணுங்க", "கால் பண்ணுங்க", "லிமிடெட்"],
}
TANGLISH = {
    "WHEN": ["inniki", "inniku", "innaiku", "naalai", "naalaiku", "kaalai", "kalaila",
             "saayangalam", "raathiri", "night"],
    "WHERE": ["pakkathula", "pakkam", "kitta", "edhire", "kadarkarai", "kovil", "theru"],
    "HOW": ["nadandhu", "nadanthu", "bus-la", "auto-la", "nimisham"],
    "COST": ["ilavasam", "rubaai", "kattanam"],
    "TIP": ["munnadi", "kootam", "koottam", "seekiram", "marakkama", "local-a", "locals"],
    "PROMO": ["book pannunga", "dm pannunga", "call pannunga", "offer-la"],
}


def _ta(kind):
    parts = [re.escape(s) for s in TA[kind]]
    parts += [r"\b" + re.escape(s) for s in TANGLISH[kind]]
    return "|".join(parts)


WHEN_ALL = f"(?:{DAY})|(?:{TIME})|{_ta('WHEN')}"
WHERE += "|" + _ta("WHERE")
HOW += "|" + _ta("HOW")
COST += "|" + _ta("COST")
TIP += "|" + _ta("TIP")
PROMO += "|" + _ta("PROMO")

PLACEHOLDER = re.compile(r"\{\{[^}]*\}\}")

CHECKS = [
    ("WHEN", re.compile(WHEN_ALL, re.IGNORECASE),
     "no day, date or time. A guide without WHEN is a mood board"),
    ("WHERE", re.compile(WHERE, re.IGNORECASE),
     "no place or landmark. Name it and tag the location"),
    ("HOW", re.compile(HOW, re.IGNORECASE),
     "nothing on getting there: walk, auto, bus, parking, minutes from somewhere known"),
    ("COST", re.compile(COST, re.IGNORECASE),
     "no price and no 'free'. People decide on this"),
    ("TIP", re.compile(TIP, re.IGNORECASE),
     "no local tip. This is the line nobody else has; add one"),
]


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def analyse(text):
    text = text.strip()
    found = {name: bool(p.search(text)) for name, p, _ in CHECKS}
    sents = sentences(text)
    promo_lines = [s.strip() for s in sents if re.search(PROMO, s, re.IGNORECASE)]
    promo_share = len(promo_lines) / max(len(sents), 1)
    first = text[:125]
    promo_in_hook = bool(re.search(PROMO, first, re.IGNORECASE))
    placeholders = PLACEHOLDER.findall(text)
    guide_hits = sum(found.values())

    kind = "OFFER" if (promo_share > 0.34 or promo_in_hook) else "GUIDE"
    checks = []
    for name, _, why in CHECKS:
        checks.append({"check": name, "status": "PASS" if found[name] else
                       ("FAIL" if name in ("WHEN", "WHERE") and kind == "GUIDE" else "WARN"),
                       "detail": "present" if found[name] else why})
    checks.append({"check": "ADS", "status": "PASS" if kind == "GUIDE" and len(promo_lines) <= 1
                   else "WARN",
                   "detail": (f"{len(promo_lines)} selling line(s) of {len(sents)}"
                              + (", one inside the first 125 characters" if promo_in_hook else "")
                              + (". Reads as an ad: keep it to one line, at the end"
                                 if kind == "OFFER" or len(promo_lines) > 1 else ""))})
    checks.append({"check": "UNCHECKED FACTS", "status": "WARN" if placeholders else "PASS",
                   "detail": (f"{len(placeholders)} placeholder(s): "
                              + ", ".join(placeholders[:4])
                              + ". Fill from the official source before posting")
                   if placeholders else "none left"})

    fails = sum(c["status"] == "FAIL" for c in checks)
    warns = sum(c["status"] == "WARN" for c in checks)
    verdict = "FIX" if fails or placeholders else ("REVIEW" if warns else "READY")
    return {"kind": kind, "guide_score": f"{guide_hits}/5", "promo_lines": promo_lines,
            "placeholders": placeholders, "checks": checks, "verdict": verdict}


def render(a, label=None, out=sys.stdout):
    head = f"LOCAL POST  ·  {a['kind']}  ·  guide questions answered {a['guide_score']}"
    if label:
        head += f"  ·  {label}"
    print("\n" + head, file=out)
    print("=" * min(max(len(head), 62), 78), file=out)
    for c in a["checks"]:
        print(f"  {c['status']:<5} {c['check']:<16} {c['detail']}", file=out)
    print("-" * min(max(len(head), 62), 78), file=out)
    print(f"  VERDICT  {a['verdict']}\n", file=out)


def week(text):
    posts = [p for p in re.split(r"(?m)^\s*---+\s*$", text) if p.strip()]
    results = [analyse(p) for p in posts]
    offers = sum(r["kind"] == "OFFER" for r in results)
    guides = len(results) - offers
    if not results:
        note = "no posts found"
    elif offers == 0:
        note = "no offer post this week. One in five is fine; say what you sell"
    elif guides < offers * 3:
        note = (f"{offers} offer(s) to {guides} guide(s). Too many ads: aim for about "
                "four guides to every offer, or the account stops being shown")
    else:
        note = f"{guides} guide(s) to {offers} offer(s). Good mix"
    return posts, results, {"guides": guides, "offers": offers, "note": note}


def main():
    ap = argparse.ArgumentParser(description="Check a local post is a guide, not an ad.")
    ap.add_argument("input", nargs="?", default="-", help="file, or - for stdin")
    ap.add_argument("--week", action="store_true", help="several posts split by --- lines")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()

    if args.week:
        posts, results, mix = week(raw)
        if args.json:
            print(json.dumps({"posts": results, "mix": mix}, indent=2, ensure_ascii=False))
        else:
            for i, (p, r) in enumerate(zip(posts, results), 1):
                first = p.strip().splitlines()[0][:28]
                render(r, label=f"post {i}: {first}")
            print(f"WEEK MIX  ·  {mix['note']}\n")
        ok = all(r["verdict"] != "FIX" for r in results) and "Good mix" in mix["note"]
        sys.exit(0 if ok else 1)

    a = analyse(raw)
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)
    sys.exit(0 if a["verdict"] == "READY" else 1)


if __name__ == "__main__":
    main()
