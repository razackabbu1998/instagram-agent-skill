---
name: ig-local
description: >-
  Turn local news, events and special places into Instagram posts people save
  and share: what is on, when, where, how to get there, what it costs, and the
  one tip a local would give. The business rides along in one line, never as
  the post. Use when the user says "local events", "what's happening this
  weekend", "places to visit", "things to do in <city>", "festival post",
  "local news post", "travel guide reel", "how to reach", or wants marketing
  that does not look like an ad.
---

# ig-local

The local-guide skill. For a hotel, cafe, shop, tour or any business that
lives in one place: you become the account people check before they go out.
That is the marketing. The ad is one line at the end, and it is believed
because the other forty lines were useful.

Two tools live in this folder and they run:

```bash
python3 localcheck.py post.txt              # is it a guide, or an ad?
python3 localcheck.py week.txt --week       # posts split by ---, checks the mix
python3 festivals.py ~/.claude/instagram/festivals.tsv          # next 8 weeks
python3 festivals.py ~/.claude/instagram/festivals.tsv --weeks 12 \
    --out ~/.claude/instagram/festivals.md                       # for /ig-plan
```

## The rule this whole skill is built on

**Real content first, ads inside it, never ads alone.**

| share of posts | type | what it is |
| --- | --- | --- |
| **4 in 5** | **Guide** | an event, a place, a timing, a route, local news. Useful even if the viewer never buys. One soft mention of the business at most. |
| **1 in 5** | **Offer** | the business, said plainly: the room, the package, the price, the date. Still carries one real local tip, so it is not a bare ad. |

A guide post that mentions the business does it **once, at the end, as help**:
"We're a 5 minute walk from the beach road, ask us for the shortcut." Not in
the hook, not in the first 125 characters of the caption, not in every slide.

If the user asks for an all-ad week, say plainly that accounts which only
advertise stop being shown, and offer the 4:1 version.

## The festival calendar

People plan festival trips weeks ahead, and the post that wins is the one they
saved while planning, not the one on the day. `festivals.py` reads
`~/.claude/instagram/festivals.tsv` (copy `templates/festivals.tsv`: Tamil
festivals, all-India festivals, national holidays and seasons, named in Tamil
and English) and lays out five posts per event:

| when | post |
| --- | --- |
| **3 weeks before** (the `lead` column) | PLAN guide: what, dates, where, how to get there, where to stay. The week's one offer post goes here. |
| **1 week before** | GUIDE carousel: timings, route, parking, crowd tips |
| **day before** | STORY with a countdown sticker |
| **on the day** | LIVE stories, and shoot footage for next year |
| **day after** | RECAP reel. Next year's hook |

**It never guesses a festival date.** Pongal, Deepavali, Karthigai Deepam,
Eid, Holi and most others move every year with the Tamil, lunar or Islamic
calendar. In the file they are `~MM`, the usual month, and the script only
says "confirm the date" about five weeks ahead. Look the date up on the Tamil
Nadu, Puducherry or central government holiday list, or ask the temple, the
mosque, the church or the organiser. Then write it as `YYYY-MM-DD`, with
`source` and `checked`, and the posts appear. Fixed dates (New Year, Republic
Day, Independence Day, Gandhi Jayanti, Christmas) repeat on their own.

Add the user's own local events at the end: the temple car festival, the
beach carnival, the food festival. Those are the posts nobody else has.

On a sad or tense day (a disaster, a curfew, a communal incident around a
festival), drop the ad and post only what helps people: what is closed, which
route is safe.

## Step 1: get the facts, and never invent them

Every event date, opening time, entry fee, bus number and distance in a post
is a claim someone will act on. A wrong time sends a family to a closed gate,
and they will say so in the comments.

So:

1. Read `~/.claude/instagram/local.md` if it exists (copy it from
   `templates/local.md`). It holds the user's own checked places, timings and
   routes.
2. For anything not in it, look it up from the source that owns the fact: the
   organiser's own page, the venue, the official tourism or municipal site,
   the transport operator. A blog or another reel is a lead, not a source.
3. If you cannot check it, write `{{time - check}}`, `{{entry fee - check}}`,
   and flag it. Never guess a date or a price.
4. Put the date you checked it in the notes: `checked 17 Dec`. Timings change
   by season and festival.

Ask the user for what only they know: the shortcut, the best hour for light,
where to park, which stall is actually good, what tourists get wrong. That is
the part no other account has, and it is why people follow.

## Step 2: pick the format

| what it is | format | why |
| --- | --- | --- |
| an event this week | **Reel** + **story** countdown sticker | reach now, reminder later |
| "5 places for sunrise", "where to eat after 10pm" | **Carousel** | people save lists |
| one special place | **Reel**, 15 to 30s | show the walk in, end on the view |
| how to get there | **Carousel** or story | step by step, with a map screenshot |
| local news that changes plans (road closed, festival traffic, weather, beach closed) | **Story** first, Reel if it is big | speed beats polish |
| the offer | **Carousel** or Reel | price, dates, what is included, how to book |

## Step 3: every guide post answers six questions

Run the post through these before it goes anywhere. `localcheck.py` checks for
them.

1. **WHAT** - the thing, named. "Fireworks at the beach", not "an amazing event".
2. **WHEN** - day, date, start and end time. "Sat 21 Dec, 6pm to 9pm".
3. **WHERE** - the place by its real name, plus a landmark. Tag the location.
4. **HOW** - how to get there: walk, auto, bus number, parking, minutes from a
   known point.
5. **COST** - entry fee, or "free". Price ranges for food.
6. **TIP** - the one thing a local knows. Go at 5:40, the side gate is
   quicker, carry cash, closed Mondays.

A post missing WHEN or WHERE is not a guide, it is a mood. Fix it.

## Step 4: write it

Hooks for local content, mapped to `ig-reel/hooks.json` where they fit:

- "Nobody tells tourists this about {{place}}" (#3 Nobody Tells You)
- "{{n}} things to do in {{city}} this weekend, and number 3 is free"
- "Go to {{place}} at {{time}}, not {{time}}. Here's why."
- "{{event}} is on {{day}}. Here's how to actually get there."
- "Locals only go to {{place}} before {{time}}."
- "Road to {{place}} is closed till {{time}}. Use this instead."

Then hand the draft to the other skills, in this order:

1. `/ig-reel` or `/ig-carousel` for the script or slides.
2. `/ig-caption` for the caption. Put WHEN and WHERE in the first 125
   characters. Hashtags: five at most, local ones (#city, #citytourism,
   #area, the event's own tag).
3. `/ig-human` to strip the machine tone.
4. `python3 localcheck.py` to confirm it is a guide and not an ad.

## Step 5: the ad, done properly

Inside a guide post, one line, at the end:

- "Staying near {{place}}? We're {{n}} min away. Link in bio."
- "Ask at our front desk for the shortcut."
- "We pack breakfast boxes for sunrise trips, just ask."

The offer post (1 in 5) says the price and the dates plainly, and still ends
with one real local tip so it is worth saving.

## Tamil and English

Locals search and watch in Tamil. Visitors from outside the state and abroad
watch in English. A local guide account needs both, and `voice.md` says how
the user does it. If it does not, ask.

- **One video, both audiences:** speak in one language, put the on-screen
  text in the other. Times, prices and place names on screen in both: "6 PM /
  மாலை 6 மணி".
- **Caption:** the language of the person most likely to act goes first,
  because only the first 125 characters show. Then a blank line, then the
  other language. Keep WHEN and WHERE inside the first 125 in the first one.
- **Place names:** write them the way the sign and Google Maps write them, so
  people can search. Add the Tamil name once.
- **Hashtags:** five at most, mixed: one Tamil tag (#புதுச்சேரி), the
  English city tag (#pondicherry), and the area or event tag.
- **Tanglish** (Tamil in English letters) is fine for captions and comments if
  that is how the user writes. `localcheck.py` reads Tamil script and common
  Tanglish words.
- **News in Tamil:** quote the official Tamil wording when it exists, rather
  than translating the English notice back.

## Local news: the lines not to cross

- Only report what an official or primary source says, and name the source.
  No rumours, no "I heard".
- Never attach an ad to an accident, a death, a disaster or a protest. Post
  the useful facts (what is closed, which route to take) and nothing else.
- Keep out of politics unless it changes a visitor's plans, and then stick to
  the plan change.
- Do not use other people's photos or reels without permission. Credit and ask,
  or shoot your own.

## Collabs that work locally

Event organisers, cafes, guides and shops near the business. Use Instagram's
Collab post so it lands in both feeds. `/ig-dm` writes the pitch. Offer them
something real: a feature in your weekend guide, not a follow-for-follow.

## Output

```
LOCAL POST  ·  GUIDE  ·  Reel 20s  ·  Sat 21 Dec

HOOK     Go to {{place}} at 5:40am, not 6. Here's why.
WHAT     sunrise over {{place}}
WHEN     Sat 21 Dec, sunrise {{6:2x - check}}, gate opens {{time - check}}
WHERE    {{place}}, near {{landmark}}  (location tag)
HOW      12 min walk from {{known point}}, or auto ~{{fare - check}}
COST     free
TIP      the north end has no crowd and the light hits it first
AD LINE  "We're 5 min from the beach road. Ask us for the shortcut."

CHECK    2 facts unverified - marked {{... - check}}. Fill before posting.
```

Write the post to the user. Nothing is posted anywhere. Log what went out to
`~/.claude/instagram/log.md` so `/ig-plan` does not repeat the same place next
week.
