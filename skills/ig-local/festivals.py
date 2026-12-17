#!/usr/bin/env python3
"""
festivals.py - turn a festival and season calendar into a posting schedule,
so the "how to get there and where to stay" posts go out while people are
still planning, not on the day.

Every event gets five posts, counted back from its date:

  T-21  PLAN      the guide people save: what, dates, where, how to get there,
                  where to stay. The week's one offer post can go here.
  T-7   GUIDE     timings, route, parking, crowd tips. Carousel.
  T-1   STORY     "tomorrow" story with a countdown sticker.
  T0    LIVE      stories on the day. Shoot footage for next year.
  T+1   RECAP     the reel of what it looked like. Next year's hook.

Change the first lead time per event with the `lead` column.

The calendar is a tab-separated file with a header line:

    event    date        end         where     source               checked     lead  note
    Pongal   ~01                                tourism site                          date moves
    Christmas 12-25                  churches   -                                     fixed
    Carnival 2027-01-10  2027-01-12  beach rd   organiser's page     2026-12-01  28

`date` takes three forms, and the difference matters:
  2027-01-10   one confirmed date, this year only
  12-25        the same date every year (Christmas, Independence Day)
  ~01          the usual month only, NOT a date. Festivals on the Tamil or
               lunar calendar move every year. This script will not guess
               them: it tells you when to confirm the date instead.

Nothing here knows festival dates on its own. Confirm each one from the
organiser, the temple, or the tourism or government holiday list, and write
the date you checked in `checked`.

Usage
  python3 festivals.py calendar.tsv                    # next 8 weeks from today
  python3 festivals.py calendar.tsv --from 2027-01-01 --weeks 12
  python3 festivals.py calendar.tsv --out ~/.claude/instagram/festivals.md
  python3 festivals.py calendar.tsv --json
"""

import argparse
import datetime as dt
import json
import os
import re
import sys

STEPS = [  # (offset in days, label, what to post)
    (None, "PLAN", "guide: what, dates, where, how to get there, where to stay. "
                   "Good week for the offer post"),
    (-7, "GUIDE", "timings, route, parking, crowd tips. Carousel people save"),
    (-1, "STORY", "'tomorrow' story with a countdown sticker"),
    (0, "LIVE", "stories on the day. Shoot footage for next year's posts"),
    (1, "RECAP", "reel of what it looked like. Becomes next year's hook"),
]
DEFAULT_LEAD = 21
STALE_DAYS = 60          # a checked date older than this gets re-checked
CONFIRM_AHEAD = 35       # days before the usual month to confirm a moving date


def parse_date(s):
    try:
        return dt.date.fromisoformat(s.strip())
    except (ValueError, AttributeError):
        return None


def read_calendar(path):
    if path == "-":
        raw = sys.stdin.read()
    else:
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
    lines = [l for l in raw.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    if not lines:
        return []
    cols = [c.strip().lower() for c in lines[0].split("\t")]
    if "event" not in cols or "date" not in cols:
        raise SystemExit("calendar needs a tab-separated header with at least: event, date")
    rows = []
    for line in lines[1:]:
        cells = [c.strip() for c in line.split("\t")]
        cells += [""] * (len(cols) - len(cells))
        r = dict(zip(cols, cells))
        if r.get("event"):
            rows.append(r)
    return rows


def occurrences(row, start, end):
    """Dates the event falls on inside [start, end], plus any warnings.

    Returns (list of (date, end_date)), list of warnings, and for a ~MM row
    the first day of its usual month so the caller can say when to confirm.
    """
    d = row.get("date", "").strip()
    warns = []
    found = []
    usual = None
    span = 0
    if parse_date(row.get("end", "")) and parse_date(d):
        span = (parse_date(row["end"]) - parse_date(d)).days

    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
        day = parse_date(d)
        if day is None:
            warns.append(f"date '{d}' is not a real date")
        else:
            found.append((day, day + dt.timedelta(days=max(span, 0))))
    elif re.fullmatch(r"\d{2}-\d{2}", d):
        mm, dd = map(int, d.split("-"))
        for year in range(start.year, end.year + 2):
            try:
                found.append((dt.date(year, mm, dd),) * 2)
            except ValueError:
                warns.append(f"date '{d}' is not a real day")
                break
    elif re.fullmatch(r"~\d{1,2}", d):
        month = int(d[1:])
        if not 1 <= month <= 12:
            warns.append(f"usual month '{d}' is not a month")
        else:
            for year in range(start.year, end.year + 2):
                first = dt.date(year, month, 1)
                if first >= start - dt.timedelta(days=31):
                    usual = first
                    break
    else:
        warns.append(f"date '{d or '(blank)'}' - use YYYY-MM-DD, MM-DD or ~MM")
    return found, warns, usual


def schedule(rows, start, weeks):
    end = start + dt.timedelta(weeks=weeks)
    horizon = end + dt.timedelta(days=DEFAULT_LEAD + 40)
    actions, todo = [], []
    for r in rows:
        name = r["event"]
        try:
            lead = int(r.get("lead") or DEFAULT_LEAD)
        except ValueError:
            lead = DEFAULT_LEAD
        found, warns, usual = occurrences(r, start, horizon)
        for w in warns:
            todo.append({"date": start.isoformat(), "event": name, "todo": w})

        if usual is not None:
            confirm_by = usual - dt.timedelta(days=CONFIRM_AHEAD)
            if confirm_by <= end:
                todo.append({
                    "date": max(confirm_by, start).isoformat(), "event": name,
                    "todo": (f"usually in {usual:%B}, date moves every year. Confirm the "
                             f"{usual.year} date from {r.get('source') or 'an official source'}"
                             f" and write it as YYYY-MM-DD. No posts are planned until then"),
                })
            continue

        is_fixed = bool(re.fullmatch(r"\d{2}-\d{2}", r.get("date", "").strip()))
        for day, last in found:
            plan = []
            for offset, label, what in STEPS:
                when = day - dt.timedelta(days=lead) if offset is None else (
                    last + dt.timedelta(days=offset) if offset > 0 else day + dt.timedelta(days=offset))
                plan.append((when, label, what))
            if not any(start <= when <= end for when, _, _ in plan):
                continue
            for when, label, what in plan:
                if start <= when <= end:
                    actions.append({"date": when.isoformat(), "event": name, "step": label,
                                    "event_date": day.isoformat(), "where": r.get("where", ""),
                                    "post": what})
            if plan[0][0] < start <= day:
                todo.append({"date": start.isoformat(), "event": name,
                             "todo": f"PLAN post was due {plan[0][0]:%d %b}. Post it now, "
                                     "it is still useful"})
            if not is_fixed:
                checked = parse_date(r.get("checked", ""))
                if checked is None:
                    todo.append({"date": start.isoformat(), "event": name,
                                 "todo": "no 'checked' date. Confirm with the source before posting"})
                elif (start - checked).days > STALE_DAYS:
                    todo.append({"date": start.isoformat(), "event": name,
                                 "todo": f"last checked {checked:%d %b %Y}. Check again, "
                                         "timings change"})
                if not r.get("source"):
                    todo.append({"date": start.isoformat(), "event": name,
                                 "todo": "no source. Say where the date and timings come from"})
    actions.sort(key=lambda a: (a["date"], a["event"]))
    todo.sort(key=lambda t: (t["date"], t["event"]))
    # one line per event per problem
    seen, unique = set(), []
    for t in todo:
        k = (t["event"], t["todo"])
        if k not in seen:
            seen.add(k)
            unique.append(t)
    return {"from": start.isoformat(), "to": end.isoformat(), "actions": actions, "todo": unique}


def fmt(d):
    return dt.date.fromisoformat(d).strftime("%a %d %b")


def render(s, out=sys.stdout):
    head = f"FESTIVAL CALENDAR  ·  {fmt(s['from'])} to {fmt(s['to'])}"
    print("\n" + head + "\n" + "=" * 78, file=out)
    if not s["actions"]:
        print("  nothing to post in this window", file=out)
    for a in s["actions"]:
        print(f"  {fmt(a['date'])}  {a['step']:<6} {a['event']}  "
              f"(on {fmt(a['event_date'])})", file=out)
        print(f"  {'':<10}  {'':<6} {a['post']}", file=out)
    if s["todo"]:
        print("-" * 78 + "\nTO CHECK FIRST", file=out)
        for t in s["todo"]:
            print(f"  {fmt(t['date'])}  {t['event']}", file=out)
            print(f"  {'':<10}  {t['todo']}", file=out)
    print("\n  Dates come from your calendar file, not from this script. A wrong date "
          "sends\n  people to an empty beach: confirm with the source.\n", file=out)


def to_markdown(s):
    lines = [f"# Festival posting plan, {s['from']} to {s['to']}", ""]
    for a in s["actions"]:
        lines.append(f"- **{a['date']}** {a['step']} - {a['event']} (on {a['event_date']}): "
                     f"{a['post']}")
    if s["todo"]:
        lines += ["", "## To check first", ""]
        lines += [f"- {t['event']}: {t['todo']}" for t in s["todo"]]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Festival calendar to posting schedule.")
    ap.add_argument("input", nargs="?", default="-", help="calendar TSV, or - for stdin")
    ap.add_argument("--from", dest="start", help="start date YYYY-MM-DD (default today)")
    ap.add_argument("--weeks", type=int, default=8, help="how far ahead (default 8)")
    ap.add_argument("--out", help="also write the plan as markdown here")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    start = parse_date(args.start) if args.start else dt.date.today()
    if start is None:
        raise SystemExit("--from must be YYYY-MM-DD")
    s = schedule(read_calendar(args.input), start, args.weeks)
    if args.json:
        print(json.dumps(s, indent=2, ensure_ascii=False))
    else:
        render(s)
    if args.out:
        path = os.path.expanduser(args.out)
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(to_markdown(s))
        print(f"wrote {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
