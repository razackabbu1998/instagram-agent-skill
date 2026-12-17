#!/usr/bin/env python3
"""
mix.py - do guide posts or ad posts bring the bookings? Your numbers, not ours.

/ig-local is built on a claim: four useful guide posts to every offer post
sells more than offers alone. That is a prior. This tests it on the user's
own account, from their own Insights and their own booking record.

For every post it computes, per 1,000 accounts reached:
  saves     people keeping it for the trip
  shares    people sending it to whoever they are travelling with
  dms       conversations started from it
  bookings  bookings you can tie to it (see "Tracking" below)

then compares guide posts against offer posts on medians and totals, says how
confident the comparison is, and checks the actual mix against 4:1.

Input: a tab-separated file with a header. Only `reach` is required; use the
columns you have. `type` is guide or offer; leave it blank and give `caption`
instead, and the post is classified with ig-local/localcheck.py.

    date        type    format    reach   saves  shares  dms  bookings  caption
    2027-01-03  guide   reel      8,400   310    95      14   2
    2027-01-05  offer   carousel  2.1K    12     3       6    1

Tracking, which is the part most accounts skip: a booking only counts if you
know where it came from. Ask every guest "how did you find us?", note the post
when a DM mentions one, give each campaign its own keyword or bio link. A post
with no booking data is left out of the booking comparison, not counted as 0.

Usage
  python3 mix.py posts.tsv
  python3 mix.py posts.tsv --json
"""

import argparse
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ig-local"))
try:
    from localcheck import analyse as classify_post   # noqa: E402
except ImportError:
    classify_post = None

METRICS = ["saves", "shares", "dms", "bookings"]
ALIASES = {
    "accounts reached": "reach", "reached": "reach",
    "messages": "dms", "conversations": "dms", "dm": "dms", "replies": "dms",
    "sends": "shares", "booking": "bookings", "kind": "type", "post": "caption",
    "text": "caption", "revenue": "revenue",
}
MIN_N = 5                # per group, before any conclusion is drawn


def parse_count(cell):
    """'8,400', '2.1K', '1.2M' -> int; blank or '-' -> None."""
    s = (cell or "").strip().replace(",", "").replace(" ", "").lower()
    m = re.match(r"^(\d+(?:\.\d+)?)([kmb]?)$", s)
    if not m:
        return None
    return int(round(float(m.group(1)) * {"": 1, "k": 1e3, "m": 1e6, "b": 1e9}[m.group(2)]))


def read_posts(path):
    if path == "-":
        raw = sys.stdin.read()
    else:
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
    lines = [l for l in raw.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    if not lines:
        return []
    cols = [ALIASES.get(c.strip().lower(), c.strip().lower()) for c in lines[0].split("\t")]
    if "reach" not in cols:
        raise SystemExit("need a tab-separated header with at least a 'reach' column")
    posts = []
    for line in lines[1:]:
        cells = [c.strip() for c in line.split("\t")]
        cells += [""] * (len(cols) - len(cells))
        r = dict(zip(cols, cells))
        r["reach"] = parse_count(r.get("reach"))
        if not r["reach"]:
            continue
        for m in METRICS + ["revenue"]:
            r[m] = parse_count(r.get(m, ""))
        t = (r.get("type") or "").strip().lower()
        r["classified"] = False
        if t in ("ad", "ads", "promo", "offer", "sale"):
            r["type"] = "offer"
        elif t in ("guide", "content", "real", "local", "event", "place"):
            r["type"] = "guide"
        elif r.get("caption") and classify_post:
            r["type"] = classify_post(r["caption"])["kind"].lower()
            r["classified"] = True
        else:
            r["type"] = None
        posts.append(r)
    return posts


def per_k(post, metric):
    v = post.get(metric)
    return None if v is None else v * 1000 / post["reach"]


def summarise(group):
    out = {"n": len(group), "reach": sum(p["reach"] for p in group)}
    for m in METRICS:
        rates = [per_k(p, m) for p in group if p.get(m) is not None]
        out[m] = {
            "n": len(rates),
            "median_per_1k": round(statistics.median(rates), 2) if rates else None,
            "total": sum(p[m] for p in group if p.get(m) is not None),
        }
    rev = [p["revenue"] for p in group if p.get("revenue") is not None]
    out["revenue"] = sum(rev) if rev else None
    return out


def compare(g, o, metric):
    """One finding line, with the confidence it deserves."""
    a, b = g[metric], o[metric]
    if not a["n"] or not b["n"]:
        return None
    ga, ob = a["median_per_1k"], b["median_per_1k"]
    n = min(a["n"], b["n"])
    sure = "too few posts to call it" if n < MIN_N else (
        "a pattern, not proof" if n < 15 else "a solid pattern on this account")
    if ga == ob:
        lead = "level"
    elif ob == 0 or (ga and ga >= ob * 1.25):
        lead = f"guides ahead{f', {ga / ob:.1f}x' if ob else ''}"
    elif ga == 0 or (ob and ob >= ga * 1.25):
        lead = f"offers ahead{f', {ob / ga:.1f}x' if ga else ''}"
    else:
        lead = "about level"
    return {"metric": metric, "guide": ga, "offer": ob, "lead": lead,
            "n_guide": a["n"], "n_offer": b["n"], "confidence": sure}


def analyse(posts):
    typed = [p for p in posts if p["type"] in ("guide", "offer")]
    guides = [p for p in typed if p["type"] == "guide"]
    offers = [p for p in typed if p["type"] == "offer"]
    g, o = summarise(guides), summarise(offers)
    findings = [f for f in (compare(g, o, m) for m in METRICS) if f]

    total_bookings = (g["bookings"]["total"] or 0) + (o["bookings"]["total"] or 0)
    notes = []
    if total_bookings:
        share = g["bookings"]["total"] / total_bookings
        notes.append(f"{g['bookings']['total']} of {total_bookings} tracked bookings "
                     f"({share:.0%}) came from guide posts, which were "
                     f"{len(guides)} of {len(typed)} posts.")
        per_rate = next((f for f in findings if f["metric"] == "bookings"), None)
        if per_rate and per_rate["lead"].startswith("offers") and share > 0.5:
            notes.insert(0, (f"Offers convert more of the people they reach, but guides reached "
                             f"{g['reach']:,} people against {o['reach']:,} and brought more "
                             "bookings in total. Keep both: guides fill the funnel, offers close it."))
        elif per_rate and per_rate["lead"].startswith("guides"):
            notes.insert(0, "Guides win on bookings per person reached as well as on reach. "
                            "The 4:1 mix is earning its keep.")
        elif per_rate and per_rate["lead"].startswith("offers") and share <= 0.5:
            notes.insert(0, "Offers bring most of the bookings and convert better. Guides "
                            "may still be building the audience the offers sell to: check "
                            "whether offer reach rose in the weeks after strong guides.")
    else:
        notes.append("No booking data yet, so this compares on saves, shares and DMs only. "
                     "Start tracking where each booking came from (see /ig-audit).")
    if offers:
        ratio = len(guides) / len(offers)
        notes.append(f"Actual mix {len(guides)} guides : {len(offers)} offers "
                     f"({ratio:.1f} to 1). The plan is about 4 to 1.")
    elif guides:
        notes.append("No offer posts at all. One in five is fine: say what you sell.")
    untyped = len(posts) - len(typed)
    if untyped:
        notes.append(f"{untyped} post(s) had no type and no caption, and were left out.")
    classified = sum(1 for p in typed if p["classified"])
    if classified:
        notes.append(f"{classified} post(s) were typed from the caption by localcheck.py. "
                     "Check those by eye.")
    notes.append("Guides and offers feed each other: an offer often sells to people a guide "
                 "brought in weeks earlier. Read this as which posts start the conversation, "
                 "not as proof of what caused each booking.")
    return {"n": len(posts), "guide": g, "offer": o, "findings": findings, "notes": notes,
            "posts": [{"date": p.get("date", ""), "type": p["type"], "reach": p["reach"],
                       **{f"{m}_per_1k": (round(per_k(p, m), 2) if p.get(m) is not None else None)
                          for m in METRICS}} for p in typed]}


def fmt(v):
    return "-" if v is None else (f"{v:.2f}" if v < 1 else f"{v:.1f}")


def render(a, out=sys.stdout):
    g, o = a["guide"], a["offer"]
    head = f"GUIDE vs OFFER  ·  {a['n']} posts  ·  {g['n']} guide, {o['n']} offer"
    print("\n" + head + "\n" + "=" * 78, file=out)
    print(f"  {'per 1,000 reached (median)':<30}{'GUIDE':>10}{'OFFER':>10}   verdict", file=out)
    for f in a["findings"]:
        print(f"  {f['metric']:<30}{fmt(f['guide']):>10}{fmt(f['offer']):>10}   "
              f"{f['lead']}  ({f['confidence']}, n={f['n_guide']}/{f['n_offer']})", file=out)
    print(f"  {'total reach':<30}{g['reach']:>10,}{o['reach']:>10,}", file=out)
    print(f"  {'total bookings tracked':<30}{g['bookings']['total']:>10}"
          f"{o['bookings']['total']:>10}", file=out)
    per_post = lambda grp: (grp["bookings"]["total"] / grp["bookings"]["n"]
                            if grp["bookings"]["n"] else None)
    print(f"  {'bookings per post (mean)':<30}{fmt(per_post(g)):>10}{fmt(per_post(o)):>10}",
          file=out)
    if g["revenue"] is not None or o["revenue"] is not None:
        print(f"  {'revenue tracked':<30}{(g['revenue'] or 0):>10,}{(o['revenue'] or 0):>10,}",
              file=out)
    print("-" * 78, file=out)
    for n in a["notes"]:
        print("  - " + n, file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="Guide posts vs offer posts, on your own numbers.")
    ap.add_argument("input", nargs="?", default="-", help="posts TSV, or -")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    posts = read_posts(args.input)
    if not posts:
        print("no posts with reach found", file=sys.stderr)
        sys.exit(2)
    a = analyse(posts)
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)


if __name__ == "__main__":
    main()
