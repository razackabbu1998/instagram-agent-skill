# The Instagram agent skill

[![tests](https://github.com/razackabbu1998/instagram-agent-skill/actions/workflows/tests.yml/badge.svg)](https://github.com/razackabbu1998/instagram-agent-skill/actions/workflows/tests.yml)

Fourteen Claude skills that run an Instagram account. Free, MIT, no signup, no
API key, nothing to connect.

One of them writes your Reels off 26 hook formulas and scores the hook before
you waste a take on it. One goes and finds the reels that are actually working
in your niche and ranks them by how far each beat its own account. One writes
the caption and shows you exactly what the feed shows before the "... more".
One scores your profile out of 100 and rewrites what lost points. One plans the
week. One turns local events, special places, timings and directions into posts
people save, with your business as one line inside them instead of an ad.

And one is the humanizer, which is the reason the rest are usable. It strips
the em dashes, the slop vocabulary and the invisible watermark characters out
of a draft, then scores what is left against a five-check panel before you ever
see it.

**Nothing gets posted until you say yes.** These skills write. You post.

## Install

Paste this into Claude:

```
https://github.com/razackabbu1998/instagram-agent-skill

Install this skill, then confirm /ig-reel works.
```

Or do it yourself, in Claude Code:

```bash
git clone https://github.com/razackabbu1998/instagram-agent-skill.git
cp -r instagram-agent-skill/skills/ig-* ~/.claude/skills/
```

Or as a plugin:

```
/plugin marketplace add razackabbu1998/instagram-agent-skill
/plugin install instagram-agent
```

Project-local instead of global: copy the same folders into your repo's
`.claude/skills/`. No Claude Code at all? Paste any single `SKILL.md` at the top
of a chat and it runs as a mode. You lose the ten Python tools, which is most
of the point of `/ig-reel` and `/ig-human`, but the rest works.

Then spend ten minutes on `templates/voice.md`. Copy it to
`~/.claude/instagram/voice.md` and fill it in, or send Claude three of your own
reels and say "write my voice.md from these". Every skill reads that file. It
matters more here than on other platforms, because you have to say the words
out loud.

## The fourteen

| command | what it does |
| --- | --- |
| `/ig-reel` | One idea into a Reel. Three hooks from [26 formulas](skills/ig-reel/hooks.json), scored, then the script, the on-screen text and a timed beat sheet. |
| `/ig-viral` | Goes and finds what is working in your niche, ranks it by multiple over each account's own median, names the formula, writes the swipe file. |
| `/ig-caption` | The caption, linted. Shows you the 125 characters the feed actually shows before the tap. |
| `/ig-carousel` | Swipe posts. The cover that earns the swipe, slide copy, and the 1080x1350 files. |
| `/ig-story` | The daily story sequence, which sticker does which job, and the DM funnel that starts with them moving first. |
| `/ig-profile` | Scores your profile against a [12-part rubric](skills/ig-profile/rubric.json) out of 100, then rewrites in fix-first order. |
| `/ig-plan` | The week. What to post, which format, when, and the 10 accounts to engage with. |
| `/ig-human` | The humanizer. Two scripts that actually run. See below. |
| `/ig-comment` | Comments on other people's posts. Nine types, picked by what the post actually is. Never "🔥🔥🔥". |
| `/ig-reply` | The thread under your own post. Sorts into keyword / complaint / lead / question / substance / support / noise, says whether to answer in Tamil, Tanglish or English, then writes in that order. |
| `/ig-dm` | The keyword delivery, the first message, the collab pitch, and the two follow-ups. Two. |
| `/ig-repurpose` | One video, podcast or newsletter into a week of reels and carousels that each stand alone. |
| `/ig-local` | Local events, special places, timings and how to get there, as guide posts. Four real posts to every ad, and the ad is one line inside the guide. |
| `/ig-audit` | Post-mortem on what you already posted. Ranks by outlier multiple and sends per reach, not views, and tests whether guide posts or offer posts bring your bookings. |

## The ten tools that actually run

No dependencies, no network, nothing uploaded. They run on your machine, on
your text.

### Hooks

```bash
python3 hookscore.py hooks.txt              # rank your options
python3 beats.py script.txt --target 30     # time it before you shoot it
```

```
HOOK RANKING
==============================================================================
->  85.6 STRONG  Nobody tells you that your first 30 reels are supposed to f...
        weakest: SPECIFICITY (75)
    81.4 STRONG  I lost $18,000 because of one missing contract.
        weakest: ADDRESS (70)
    54.4 OK      Stop scrolling if you want to grow on Instagram in 2026 🔥
        weakest: STAKES (70)
        dealbreaker: Opens with "stop scrolling". Asking for attention proves
                     you have not earned it.
     9.6 WEAK    Hey guys, today I wanted to talk about content strategy
        weakest: FRONTLOAD (0)
        dealbreaker: Greeting. Nobody came to the feed to be greeted.
```

`beats.py` estimates how long each line takes to say, stacks them into
timecodes, and flags the four things that kill a Reel in the edit: a hook that
runs past three seconds, a beat long enough for the viewer to leave, a run of
lines with nothing concrete in them, and no loop back to the first line.

```
BEAT SHEET  ·  73 words  ·  ~26.6s at 165 wpm  ·  target 30.0s
========================================================================
  0:00.0   2.9s  HOOK    I lost $18,000 because of one missing contract.
  0:02.9  14.6s  MID     Here is the exact clause I now put in every single...
                         ^ 14.6s on one beat
  0:17.4   2.9s          Section 4. Payment on delivery, not on approval.
  0:20.4   2.9s          Approval is a feeling. Delivery is a date.
  0:23.3   3.3s  CTA     That one word change is worth $18,000 to me.
------------------------------------------------------------------------
  - Beat 2 runs past 4s. Either split the line or change what is on screen
    inside it. A static frame is where people leave.
  - Loops: the last beat repeats "$18,000" from the hook. Second watches are
    free reach.
  - 3.5s under target. Either add 9 words or shoot it short. Short is usually
    right.
```

### The caption

```bash
python3 caption.py caption.txt --keywords "client contracts,freelance pricing"
```

Instagram gives a caption about 125 characters in the feed and hides the rest
behind a tap. Almost every caption that fails, fails there. So the first thing
this prints is that window, as a box, the way a scrolling stranger reads it:

```
  WHAT THE FEED SHOWS
  +------------------------------------------------------+
  | I lost $18,000 because of one missing clause in a    |
  | contract, and the worst part is that I had read the  |
  | thing twice before I si                              |
  +-------------------------------------------- ... more +

  PASS  LENGTH            389 / 2200 characters
  WARN  FIRST LINE        133 characters, so it gets cut at 125 mid-thought
  PASS  HOOK IS CONCRETE  2 numbers or names in the visible window
  PASS  HASHTAGS          3 tags: #freelance #contracts #agencyowner
  PASS  ONE ASK           one call to action: comment a keyword
  WARN  SEARCH TERMS      1/2 present. Missing: client contracts
```

It enforces the current hashtag cap, which is **five per post**, not thirty.
Instagram cut it on 18 December 2025.

### The humanizer

```bash
python3 humanize.py draft.txt --report      # clean it, show every change
python3 detect.py draft.txt                  # score it, five checks
python3 detect.py before.txt after.txt       # prove the delta
```

**What comes out automatically:**

- **Invisible characters.** Zero-width spaces and joiners, word joiners, soft
  hyphens, byte-order marks, Unicode tag characters, invisible separators,
  non-breaking and narrow spaces. Your keyboard does not make these. They
  survive copy-paste and they are invisible in every editor you own.
- **Typography.** Em dash to comma, en dash to hyphen, curly quotes to
  straight, ellipsis to three dots, and the orphaned punctuation that leaves.
- **The lexicon.** 154 stock words and phrases with plain-English replacements.
  The last block of it is Instagram-specific: "stop scrolling", "in today's
  video", "follow for more", "tag someone who needs this", "the algorithm
  loves", "run don't walk". It lives in
  [`slop.json`](skills/ig-human/slop.json) and it is meant to be edited.

**What gets flagged instead of fixed:** "It's not just X, it's Y", rule-of-three
triads, the video preamble, emoji bullet lists, three shouted words in a row,
hashtag walls, reflex follow bait, uniform sentence length. Changing the shape
of a sentence needs judgement, so those come back for a rewrite rather than
getting mangled by a regex.

Run against a caption written to be as bad as possible:

```
  BURSTINESS    ###################.....  78.4
  SPECIFICITY   #############...........  53.6    3.4 concrete markers per 100 words
  SLOP DENSITY  ........................   0.0    20 stock terms, 23.0 per 100 words
  FINGERPRINT   ################........  68.7    1 em dash
  VOICE         #################.......  70.0    9 structural tells
  ------------------------------------------------------------
  HUMAN SCORE   ########................  32.5   FLAGGED
```

After `humanize.py`, with the flagged structures still unrewritten:

```
  HUMAN SCORE   ###################.....  79.7   PASS    (+47.2)
```

### The daily story

```bash
python3 daily.py --config ~/.claude/instagram/story.json
```

A five-frame "today in your city" story in Tamil and English: good morning
with the date and **sunrise and sunset calculated from your location**, what
is on today from your festival calendar, a heads-up frame for weather and
closures, a sticker (a countdown when a festival is within a week, otherwise
one that changes by weekday), and a local tip, with the business's one line
only on ad days. Weather and closures are left for you to fill from an
official source on the morning. Settings go in
[`templates/story.json`](templates/story.json).

### Guide posts vs offer posts

```bash
python3 mix.py ~/.claude/instagram/posts.tsv
```

Tests the 4:1 rule on your own account. From your Insights and your booking
record ([`templates/posts.tsv`](templates/posts.tsv)) it compares guide posts
and offer posts on saves, shares, DMs and bookings per 1,000 people reached,
and on totals, and says how confident the comparison is. Bookings only count
when you know which post they came from; `/ig-audit` says how to track that.

### The festival calendar

```bash
python3 festivals.py ~/.claude/instagram/festivals.tsv --weeks 8
```

Copy [`templates/festivals.tsv`](templates/festivals.tsv): Tamil festivals
(Pongal, Thaipusam, Masi Magam, Puthandu, Aadi Perukku, Vinayagar Chathurthi,
Navaratri, Deepavali, Karthigai Deepam), all-India festivals (Holi, Shivaratri,
Eid, Easter, Onam, Durga Puja and more), the national holidays and the
seasons, named in Tamil and English. For each event it schedules a plan post
three weeks out, a guide a week out, a story the day before, live stories on
the day and a recap the day after.

It does not know festival dates. Most of them move every year, so they sit in
the file as a usual month and the script tells you when to confirm the real
date from the government holiday list, the temple or the organiser. Fixed
dates like Christmas and Independence Day repeat on their own.

### The local guide check

```bash
python3 localcheck.py post.txt              # guide or ad? six questions answered?
python3 localcheck.py week.txt --week       # posts split by ---, checks the 4:1 mix
```

Checks that a local post answers WHAT, WHEN, WHERE, HOW to get there, COST and
a local TIP, counts the selling lines, and refuses to pass a post that still
has a `{{time - check}}` placeholder in it. It reads words, not facts: it can
say a time is missing, not that the time is right. Fill `templates/local.md`
with your own checked places and timings first.

### The swipe file

```bash
python3 swipe.py captured.tsv --out ~/.claude/instagram/swipe.md
```

Raw views are not evidence. A 2,000,000-follower account doing 400,000 views
had a quiet Tuesday. A 4,000-follower account doing 400,000 views found
something. `swipe.py` ranks on the multiple over each account's own median,
names the hook formula, and prints what separates the top third from the
bottom third.

```
SWIPE FILE  ·  4 reels  ·  4 accounts  ·  baseline: account median
==============================================================================
    60.0x  hook  57  #9  The Steal              @c                 180,000
           "steal this four line follow up it took me two years"
    37.5x  hook  86  #3  Nobody Tells You       @a                 412,000
           "nobody tells you that your first 30 reels are supposed to flop"
     1.3x  hook  13  -   unclassified           @b               1,200,000
           "in this video I am going to show you my morning routine"
```

## What was actually measured, which is the part worth reading

This test was run by the original author, Jake Schincariol, on the upstream
repo before it was forked here. It has not been re-run in this fork. The
numbers below are his, reported as he published them.

He did not want to publish a hook scorer on the claim that it feels right, so
he tested it. The corpus is **74 real short-form hooks**: the first three seconds
of the auto-caption track from the top eight and bottom eight performing shorts
on each of five channels, view counts from 931 to 550,000.

They are YouTube Shorts rather than Reels, because Instagram does not hand you
view counts you can collect without logging into somebody's account, and
scraping it would violate the Terms this repo tells you not to violate. The
hook grammar is the same and the sourcing is public. That is a real limitation
and it is stated here rather than buried.

**Three results, two of them uncomfortable:**

**1. It catches bad hooks well.** Against ten hooks written deliberately badly,
AUC 0.83, and nine of the ten scored below the median of the real corpus. If
your hook opens on a greeting, a preamble or nothing concrete, this tells you.

**2. It does not pick winners.** Separating a good creator's hits from that
same creator's misses: **AUC 0.56, where 0.50 is a coin flip.** Of the five
checks, only SPECIFICITY separated the bands meaningfully, by 60 points of
median. STAKES and ADDRESS had identical medians in both bands, which means on
this corpus they measured nothing.

So the honest use is: kill the obviously weak hooks before you shoot them, then
trust your own retention graph. Nothing that reads text can tell you which of
two decent hooks will travel, because that is decided by your face, your edit,
your audio and who Instagram shows it to.

**3. The formula classifier was broken and the test is what caught it.** The
`match` regexes in `hooks.json` were written off the author's own templates, and they
named **8%** of real hooks. People do not speak in templates. Rewriting them
against actual transcribed speech took it to **49%**, and four formulas went
into the set because they kept appearing and were not there: Contrarian Flip,
The Statistic, The Reveal, Someone Else's Result, plus The Superlative. On the
other 51% it abstains, which is correct: a lot of short-form is podcast clips
that have no hook formula at all.

One fixed bug worth naming: `SPECIFICITY` only counted digits, so "zero
dollars" and "three marketing books" scored as having nothing concrete in them.
Spoken hooks say their numbers out loud.

If you re-run this on a bigger or cleaner corpus and get a different answer,
the original author asked to hear about it at
[Jakeschincariol/instagram-agent-skill](https://github.com/Jakeschincariol/instagram-agent-skill).
The measurement script is not in the repo because it depends on `yt-dlp`, but
the method is four lines and is written out in
[`/ig-viral`](skills/ig-viral/SKILL.md).

**What changed in this fork since that test.** The English scoring is the same:
the tests check that the example hooks above still score 85.6, 81.4 and 9.6.
The Tamil and Tanglish additions (stakes words, pronouns, polite commands,
timing Tamil at its own rate) came after the test and **have not been measured
on real hooks**. They are reasonable guesses. If you score your own Tamil reels
against your retention graphs, that is the first real evidence for them.

## Tamil and English

Videos, captions and local posts can be in Tamil, English or both.

- `beats.py` times Tamil-script words at their own rate (`--wpm-ta`, default
  120, a starting guess: time yourself and set it).
- `hookscore.py` counts Tamil words, and reads common Tamil and Tanglish
  stakes words and polite commands ("போங்க", "paarunga").
- `caption.py` counts Tamil hashtags toward the five-tag cap.
- `localcheck.py` reads Tamil and Tanglish for when, where, how, cost and tips.
- `humanize.py` flags Tamil stock phrases ("மறக்க முடியாத அனுபவம்") and
  newspaper structures ("என்பது குறிப்பிடத்தக்கது"), and with `--tamil-spoken`
  turns formal written Tamil into spoken Tamil ("இருக்கிறது" to "இருக்கு",
  "நீங்கள்" to "நீங்க"). The lists are in
  [`slop_ta.json`](skills/ig-human/slop_ta.json); edit them for your dialect.
- `detect.py` scores mostly-Tamil drafts on the Tamil lists: written-vs-spoken
  Tamil and Tamil stock phrases.
- `langsort.py` sorts comments and DMs into complaint, booking lead, question,
  support and noise, and says whether to answer in Tamil, Tanglish or English.
  `/ig-reply` and `/ig-dm` have reply starters in all three.

Fill in the Language section of `templates/voice.md` so every skill knows which
language goes where.

## The fine print, which is the honest part

**These skills do not post to Instagram.** There is a real Content Publishing
API for Professional accounts, and it needs a Meta developer app, a linked
Page, a long-lived token and app review, which is not a thing a skill can hand
you. Everything else people use to automate posting, commenting, following or
DMing is browser automation or a third-party tool, and both violate
[Instagram's Terms of Use](https://help.instagram.com/581066165581870) and get
accounts action-blocked. So every skill here ends the same way: a copy-ready
block, and you post it. That is not a limitation bolted on afterwards, it is
the design, and it is why the approval gate is real rather than a setting.

The one exception is keyword auto-replies in DMs, which Instagram supports
through its own tools and approved partners, and which only fire after somebody
comments first. `/ig-dm` says where that line is.

**`/ig-viral` reads, it does not scrape.** Ten accounts, a dozen reels each, at
human speed, with you driving your own browser. It never asks for your password
and never logs in as you. Automated collection at volume is the thing that gets
accounts restricted, and a crawler is not what this is.

**The five detection checks are local heuristics, not detector APIs.** They are
modelled on the signals public detectors key on and they run entirely on your
machine. They are not GPTZero, Originality, Copyleaks, Winston or Turnitin,
they do not call those services, and they cannot promise those verdicts. Fixing
what they measure tends to move those numbers, because they are measuring the
same underlying things. That is the whole claim. Nobody can honestly sell you
"undetectable", and anybody who does is selling you something.

**The invisible-character pass is real and it is narrow.** It removes the
zero-width and format characters that end up in generated text and survive a
copy-paste. That is a genuine, checkable fingerprint. It is not a claim about
defeating a cryptographic watermarking scheme, and this repo does not make one.

**Nothing here fabricates.** No invented metrics, clients or outcomes go under
your name. If a draft needs a number you have not given, it comes back with
`{{your number}}` in it and a flag, every time.

**Platform numbers go stale.** The hashtag cap moved from 30 to 5 in December
2025 while this repo was being written, and the linter had the old number in it
until the fact got checked. If something here contradicts what Instagram is
doing when you read it, Instagram is right.

## Files

```
skills/ig-reel/hooks.json          26 hook formulas: template, example, on-screen line,
                                   what it is for, how it gets ruined, and a match regex
skills/ig-reel/hookscore.py        the five-property hook panel
skills/ig-reel/beats.py            script to timed beat sheet
skills/ig-caption/caption.py       the truncation preview and the caption linter
skills/ig-human/slop.json          the lexicon: 154 terms, 18 invisible classes, 16 tells
skills/ig-human/humanize.py        the three cleaning passes
skills/ig-human/detect.py          the five-check panel
skills/ig-human/slop_ta.json       Tamil: formal-to-spoken forms, stock phrases, tells
skills/ig-human/tamil.py           the Tamil passes, shared by humanize.py and detect.py
skills/ig-viral/swipe.py           outlier ranking and formula classification
skills/ig-local/localcheck.py      the guide-or-ad check and the weekly 4:1 mix
skills/ig-local/festivals.py       festival calendar to a five-post schedule per event
skills/ig-story/daily.py           the daily "today in your city" story, with sunrise/sunset
skills/ig-reply/langsort.py        comments sorted by bucket and reply language (Tamil/Tanglish/English)
skills/ig-audit/mix.py             guide posts vs offer posts: saves, shares, DMs, bookings
skills/ig-profile/rubric.json      the 100-point profile score
templates/voice.md                 your voice profile. Fill this in first.
templates/local.md                 your checked local places, timings and routes
templates/festivals.tsv            Tamil and all-India festivals, holidays, seasons
templates/story.json               your place, location and ad days for the daily story
templates/posts.tsv                your posts' Insights and tracked bookings, for mix.py
tests/test_tools.py                regression tests: python3 -m unittest discover tests
.github/workflows/tests.yml        runs the tests on GitHub on every push and pull request
```

## Credit

Originally made by Jake Schincariol, [opusjake.ai](https://opusjake.ai), as
[Jakeschincariol/instagram-agent-skill](https://github.com/Jakeschincariol/instagram-agent-skill).
This fork, with `/ig-local` and Tamil and English support, is maintained at
[razackabbu1998/instagram-agent-skill](https://github.com/razackabbu1998/instagram-agent-skill).

Sibling repo, same idea for a different platform:
[linkedin-agent-skill](https://github.com/Jakeschincariol/linkedin-agent-skill).

## License

MIT. Take it, change it, ship it.
