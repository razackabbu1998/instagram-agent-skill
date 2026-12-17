#!/usr/bin/env python3
"""
daily.py - the "today in <city>" story, five frames, in Tamil and English.

What it works out itself, from your location and the date:
  - sunrise and sunset, with the standard NOAA solar formulas. These are
    computed, not looked up, and are good to about a minute for a flat
    horizon. Hills or tall buildings to the east make the real sunrise later.
  - what is on today and in the next week, from your festivals.tsv
    (see ig-local/festivals.py). Only confirmed and fixed dates count.
  - which sticker to use today, so the ask changes through the week.
  - whether today is an ad day (two days a week by default).

What it does NOT know, and leaves as {{... - check}} for you to fill:
  - the weather. Take it from IMD or a weather app on the morning.
  - road closures, power cuts, beach or temple closures. Official sources only.
  - today's local tip, unless you pass one.

Nothing is fetched from the internet and nothing is posted.

Usage
  python3 daily.py --lat 11.93 --lon 79.83 --place "Puducherry"
  python3 daily.py --lat 11.93 --lon 79.83 --place "Puducherry" \\
      --calendar ~/.claude/instagram/festivals.tsv --date 2027-01-13
  python3 daily.py --config ~/.claude/instagram/story.json
  python3 daily.py ... --lang en          # en, ta or both (default both)
  python3 daily.py ... --json

story.json holds the same options so you do not retype them:
  {"lat": 11.93, "lon": 79.83, "tz": 5.5, "place": "Puducherry",
   "place_ta": "புதுச்சேரி", "calendar": "~/.claude/instagram/festivals.tsv",
   "ad_days": ["fri", "sat"], "ad_line": "We're 5 min from the beach road. Link in bio."}
"""

import argparse
import datetime as dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ig-local"))
try:
    import festivals                              # noqa: E402
except ImportError:                               # ig-story copied on its own
    festivals = None

DAYS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAYS_TA = ["திங்கள்", "செவ்வாய்", "புதன்", "வியாழன்", "வெள்ளி", "சனி", "ஞாயிறு"]
MONTHS_TA = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்",
             "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]
KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

# The ask rotates so followers do not learn to skip it. Monday to Sunday.
STICKERS = [
    ("poll", "Where are you heading this week?", "இந்த வாரம் எங்க போறீங்க?",
     "two real places, e.g. Beach / Old town"),
    ("quiz", "What time does {{place}} open?", "{{place}} எத்தனை மணிக்கு திறக்கும்?",
     "three times, one right. Teaches the timing"),
    ("question box", "Ask me anything about {{city}}", "{{city}} பத்தி எது வேணும்னாலும் கேளுங்க",
     "every answer is next week's post"),
    ("poll", "Sunrise or sunset?", "சூரிய உதயமா, அஸ்தமனமா?",
     "cheap tap, keeps the story warm"),
    ("question box", "Coming this weekend? What do you want to see?",
     "இந்த வாரம் வர்றீங்களா? என்ன பாக்கணும்?", "the answers are your weekend guide"),
    ("poll", "Been here? Yes / Not yet", "இங்க வந்திருக்கீங்களா? ஆமா / இன்னும் இல்ல",
     "pair it with a photo of one place"),
    ("question box", "Your best spot in {{city}}?", "{{city}}ல உங்க பிடிச்ச இடம்?",
     "repost the good ones, with credit"),
]


# ---------------------------------------------------------------- the sun --
def sun_times(day, lat, lon, tz):
    """Sunrise and sunset in local time (NOAA general solar position method).

    Returns (sunrise, sunset) as datetime.time, or (None, None) on a polar
    day or night. Zenith 90.833 degrees: refraction plus the sun's radius.
    """
    n = day.timetuple().tm_yday
    gamma = 2 * math.pi / 365 * (n - 1)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(gamma) - 0.032077 * math.sin(gamma)
                       - 0.014615 * math.cos(2 * gamma) - 0.040849 * math.sin(2 * gamma))
    decl = (0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma)
            - 0.006758 * math.cos(2 * gamma) + 0.000907 * math.sin(2 * gamma)
            - 0.002697 * math.cos(3 * gamma) + 0.00148 * math.sin(3 * gamma))
    phi = math.radians(lat)
    cos_ha = (math.cos(math.radians(90.833)) / (math.cos(phi) * math.cos(decl))
              - math.tan(phi) * math.tan(decl))
    if not -1 <= cos_ha <= 1:
        return None, None
    ha = math.degrees(math.acos(cos_ha))

    def clock(minutes_utc):
        m = (minutes_utc + tz * 60) % 1440
        return (dt.datetime.combine(day, dt.time()) + dt.timedelta(minutes=m)).time()

    rise = 720 - 4 * (lon + ha) - eqtime
    sset = 720 - 4 * (lon - ha) - eqtime
    return clock(rise), clock(sset)


def hm(t):
    return t.strftime("%I:%M %p").lstrip("0") if t else "-"


def hm_ta(t):
    if not t:
        return "-"
    h = t.hour
    part = "காலை" if 4 <= h < 12 else ("மதியம்" if h < 16 else ("மாலை" if h < 19 else "இரவு"))
    return f"{part} {(h % 12) or 12}:{t.minute:02d}"


# ---------------------------------------------------------------- events --
def events_near(calendar, day, ahead=7):
    """Confirmed or fixed-date events today and in the next `ahead` days."""
    if not (festivals and calendar and os.path.exists(os.path.expanduser(calendar))):
        return [], []
    rows = festivals.read_calendar(os.path.expanduser(calendar))
    today, soon = [], []
    for r in rows:
        found, _, _ = festivals.occurrences(r, day, day + dt.timedelta(days=ahead))
        for start, end in found:
            if start <= day <= end:
                today.append({"event": r["event"], "where": r.get("where", ""),
                              "checked": r.get("checked", ""), "fixed": len(r["date"]) == 5})
            elif day < start <= day + dt.timedelta(days=ahead):
                soon.append({"event": r["event"], "date": start.isoformat(),
                             "days": (start - day).days})
    soon.sort(key=lambda e: e["days"])
    return today, soon


def names(event):
    """'New Year / புத்தாண்டு' -> ('New Year', 'புத்தாண்டு'). One name serves both."""
    if " / " in event:
        en, ta = event.split(" / ", 1)
        return en.strip(), ta.strip()
    return event, event


# ---------------------------------------------------------------- frames --
def build(day, lat, lon, tz=5.5, place="", place_ta="", calendar=None, lang="both",
          ad_days=("fri", "sat"), ad_line="", tip=""):
    rise, sset = sun_times(day, lat, lon, tz)
    wd = day.weekday()
    today, soon = events_near(calendar, day)
    city = place or "{{city}}"
    city_ta = place_ta or place or "{{city}}"
    en, ta = lang in ("en", "both"), lang in ("ta", "both")

    def line(e, t):
        out = []
        if en and e:
            out.append(e)
        if ta and t:
            out.append(t)
        return out

    frames = []
    date_en = f"{DAYS_EN[wd]} {day.day} {day:%B}"
    date_ta = f"{DAYS_TA[wd]}, {day.day} {MONTHS_TA[day.month - 1]}"
    frames.append({
        "n": 1, "role": "OPEN", "visual": "today's sky or street, shot this morning, with a hand or face in it",
        "text": line(f"Good morning, {city}. {date_en}", f"காலை வணக்கம் {city_ta}. {date_ta}")
        + line(f"Sunrise {hm(rise)}  ·  Sunset {hm(sset)}",
               f"சூரிய உதயம் {hm_ta(rise)}  ·  அஸ்தமனம் {hm_ta(sset)}"),
        "sticker": None,
    })

    if today:
        ev = today[0]
        ev_en, ev_ta = names(ev["event"])
        txt = line(f"Today: {ev_en}" + (f" at {ev['where']}" if ev["where"] else ""),
                   f"இன்னைக்கு: {ev_ta}")
        txt += line("{{timings - check with the organiser}}", "{{நேரம் - சரிபார்க்கவும்}}")
        frames.append({"n": 2, "role": "TODAY", "visual": "last year's footage, or the place now",
                       "text": txt, "sticker": None})
    else:
        frames.append({"n": 2, "role": "TODAY", "visual": "one place worth going today",
                       "text": line("{{what's on today, or one place worth going}}",
                                    "{{இன்னைக்கு என்ன இருக்கு / போக வேண்டிய ஒரு இடம்}}"),
                       "sticker": None})

    frames.append({"n": 3, "role": "HEADS UP", "visual": "text on a photo of the sky or road",
                   "text": line("{{weather - check IMD or a weather app this morning}}",
                                "{{வானிலை - இன்னைக்கு காலை சரிபார்க்கவும்}}")
                   + line("{{road, beach or temple closures - official source only, or drop this line}}",
                          "{{சாலை / கடற்கரை மூடல் - அதிகாரப்பூர்வ தகவல் மட்டும்}}"),
                   "sticker": None})

    countdown = next((e for e in soon if e["days"] <= 7), None)
    if countdown:
        frames.append({"n": 4, "role": "ASK", "visual": "photo of the place or last year's event",
                       "text": line(f"{names(countdown['event'])[0]} in {countdown['days']} "
                                    f"day{'s' if countdown['days'] > 1 else ''}",
                                    f"{names(countdown['event'])[1]} - இன்னும் {countdown['days']} நாள்"),
                       "sticker": "countdown",
                       "why": "people tap 'remind me' and Instagram tells them on the day"})
    else:
        kind, q_en, q_ta, why = STICKERS[wd]
        q_en = q_en.replace("{{city}}", city)
        q_ta = q_ta.replace("{{city}}", city_ta)
        frames.append({"n": 4, "role": "ASK", "visual": "photo of one place", "text": line(q_en, q_ta),
                       "sticker": kind, "why": why})

    is_ad_day = KEYS[wd] in [d.lower()[:3] for d in ad_days]
    close = line(tip or "{{one local tip for today}}", "" if tip else "{{இன்னைக்கு ஒரு டிப்ஸ்}}")
    if is_ad_day:
        close += [ad_line or "{{one line from the business, e.g. 'We're 5 min from the beach road. Link in bio.'}}"]
    frames.append({"n": 5, "role": "CLOSE", "visual": "the view, or the business front if it is an ad day",
                   "text": close, "sticker": "link" if is_ad_day else None})

    placeholders = sorted({t for f in frames for t in f["text"] if "{{" in t})
    return {
        "date": day.isoformat(), "place": city,
        "sunrise": hm(rise), "sunset": hm(sset),
        "today": today, "soon": soon, "ad_day": is_ad_day,
        "frames": frames, "to_fill": len(placeholders),
        "calendar_missing": bool(calendar) and not os.path.exists(os.path.expanduser(calendar)),
    }


def render(s, out=sys.stdout):
    head = (f"DAILY STORY  ·  {s['place']}  ·  {s['date']}  ·  5 frames"
            + ("  ·  ad day" if s["ad_day"] else ""))
    print("\n" + head + "\n" + "=" * 78, file=out)
    for f in s["frames"]:
        st = f"  [{f['sticker']}]" if f["sticker"] else ""
        print(f"  {f['n']}  {f['role']:<9}{st}", file=out)
        print(f"     visual: {f['visual']}", file=out)
        for t in f["text"]:
            print(f"     {t}", file=out)
        if f.get("why"):
            print(f"     why: {f['why']}", file=out)
    print("-" * 78, file=out)
    if s.get("calendar_missing"):
        print("  NOTE  festivals.tsv not found, so no festivals or countdowns. Copy "
              "templates/festivals.tsv\n        to ~/.claude/instagram/festivals.tsv.", file=out)
    if s["soon"]:
        print("  COMING UP  " + ", ".join(f"{e['event']} in {e['days']}d" for e in s["soon"][:3]),
              file=out)
    if s["to_fill"]:
        print(f"  FILL FIRST  {s['to_fill']} line(s) in {{{{...}}}}. Weather and closures from an "
              "official\n              source on the morning, never guessed.", file=out)
    print("  Sunrise and sunset are calculated for a flat horizon. Nothing is posted.\n", file=out)


def main():
    ap = argparse.ArgumentParser(description="Five-frame 'today in <city>' story.")
    ap.add_argument("--config", help="story.json with the options below")
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--tz", type=float, help="hours from UTC (default 5.5, India)")
    ap.add_argument("--place")
    ap.add_argument("--place-ta", help="the place name in Tamil")
    ap.add_argument("--calendar", help="festivals.tsv, for today's events and countdowns")
    ap.add_argument("--date", help="YYYY-MM-DD (default today)")
    ap.add_argument("--lang", choices=["en", "ta", "both"])
    ap.add_argument("--ad-days", help="comma-separated, e.g. fri,sat (default fri,sat)")
    ap.add_argument("--ad-line", help="the one line from the business on ad days")
    ap.add_argument("--tip", help="today's local tip")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    cfg = {}
    if args.config:
        with open(os.path.expanduser(args.config), encoding="utf-8") as fh:
            cfg = json.load(fh)
    pick = lambda k, d=None: (getattr(args, k) if getattr(args, k) is not None else cfg.get(k, d))
    lat, lon = pick("lat"), pick("lon")
    if lat is None or lon is None:
        raise SystemExit("need --lat and --lon (or a story.json with them). "
                         "Puducherry is about 11.93, 79.83")
    day = dt.date.fromisoformat(args.date) if args.date else dt.date.today()
    ad_days = args.ad_days.split(",") if args.ad_days else cfg.get("ad_days", ["fri", "sat"])
    s = build(day, float(lat), float(lon), tz=float(pick("tz", 5.5)), place=pick("place", ""),
              place_ta=pick("place_ta", ""), calendar=pick("calendar"), lang=pick("lang", "both"),
              ad_days=ad_days, ad_line=pick("ad_line", ""), tip=pick("tip", ""))
    if args.json:
        print(json.dumps(s, indent=2, ensure_ascii=False))
    else:
        render(s)


if __name__ == "__main__":
    main()
