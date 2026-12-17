"""Regression tests for the Python tools. Run: python3 -m unittest discover tests"""

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills")


def load(skill, name):
    path = os.path.join(ROOT, skill, name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


humanize = load("ig-human", "humanize")
caption = load("ig-caption", "caption")
swipe = load("ig-viral", "swipe")
local = load("ig-local", "localcheck")
beats = load("ig-reel", "beats")
hookscore = load("ig-reel", "hookscore")
festivals = load("ig-local", "festivals")
import datetime as dt
detect = load("ig-human", "detect")
daily = load("ig-story", "daily")
langsort = load("ig-reply", "langsort")
mix = load("ig-audit", "mix")
LEX = humanize.load_lexicon()


class Humanize(unittest.TestCase):
    def clean(self, text):
        return humanize.humanize(text, LEX)[0].strip()

    def test_strips_invisible_and_em_dash(self):
        self.assertEqual(self.clean("I tried\u200b it \u2014 it worked."), "I tried it, it worked.")

    def test_leaves_hashtags_and_handles_alone(self):
        out = self.clean("We leverage #leverage with @leverage_co. #café #புதுச்சேரி")
        self.assertIn("#leverage", out)
        self.assertIn("@leverage_co", out)
        self.assertIn("#புதுச்சேரி", out)

    def test_lower_case_start_the_writer_chose_stays(self):
        self.assertEqual(self.clean("We leverage @x.y. and #leverage."),
                         "We use @x.y. and #leverage.")
        self.assertEqual(self.clean("I saw it. basically, it works."),
                         "I saw it. basically, it works.")

    def test_deleted_opener_leaves_clean_sentence(self):
        self.assertEqual(self.clean("It works. Let's face it, nobody reads captions."),
                         "It works. Nobody reads captions.")
        self.assertEqual(self.clean("Great view. Picture this: the sun comes up."),
                         "Great view. The sun comes up.")
        self.assertEqual(self.clean("The view \u2014 here's the thing \u2014 is free."),
                         "The view is free.")
        self.assertEqual(self.clean("Use it, e.g., daily."), "Use it, e.g., daily.")

    def test_no_capital_after_ellipsis(self):
        self.assertEqual(self.clean("I said hi\u2026 then left. Ok."), "I said hi... then left. Ok.")


class Caption(unittest.TestCase):
    def test_unicode_hashtags_count_toward_cap(self):
        a = caption.analyse("Hook line here.\n\n#café #புதுச்சேரி #a #b #c #d")
        self.assertEqual(a["hashtags"][:2], ["#café", "#புதுச்சேரி"])
        self.assertEqual(next(c for c in a["checks"] if c["check"] == "HASHTAGS")["status"], "FAIL")

    def test_emoji_counted_once_with_modifiers(self):
        self.assertEqual(caption.analyse("Hi \U0001F44B\U0001F3FD \u27A1\uFE0F")["emoji"], 2)


class Swipe(unittest.TestCase):
    def test_abbreviated_counts(self):
        self.assertEqual(swipe.parse_count("1.2M"), 1_200_000)
        self.assertEqual(swipe.parse_count("412K"), 412_000)
        self.assertEqual(swipe.parse_count("48,000"), 48_000)
        self.assertIsNone(swipe.parse_count(""))

    def test_out_to_bare_filename(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "in.tsv")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write("account\tmedian\tviews\thook\n@a\t10K\t1.2M\tnobody tells you this\n")
            r = subprocess.run([sys.executable, os.path.join(ROOT, "ig-viral", "swipe.py"),
                                src, "--out", "swipe.md"], cwd=d, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("120.0x", r.stdout)
            self.assertTrue(os.path.exists(os.path.join(d, "swipe.md")))


class Local(unittest.TestCase):
    GUIDE = ("Go to Promenade Beach at 5:40am. Sat 21 Dec. Free entry. "
             "12 min walk from the bus stand. Tip: the north end has no crowd.")

    def test_full_guide_is_ready(self):
        a = local.analyse(self.GUIDE)
        self.assertEqual((a["kind"], a["verdict"]), ("GUIDE", "READY"))

    def test_bare_ad_is_offer(self):
        self.assertEqual(local.analyse("Book now! 20% off our rooms. DM us to book.")["kind"], "OFFER")

    def test_placeholder_blocks_posting(self):
        self.assertEqual(local.analyse(self.GUIDE + " Gate opens {{time - check}}.")["verdict"], "FIX")

    def test_week_mix(self):
        ad = "Book now! 20% off our rooms. DM us to book."
        _, _, mix = local.week("\n---\n".join([self.GUIDE] * 4 + [ad]))
        self.assertEqual((mix["guides"], mix["offers"]), (4, 1))
        self.assertIn("Good mix", mix["note"])
        _, _, mix = local.week(self.GUIDE + "\n---\n" + ad)
        self.assertIn("Too many ads", mix["note"])


class Tamil(unittest.TestCase):
    LINE = "புதுச்சேரி கடற்கரைக்கு காலை 5:40 மணிக்கு போங்க, 6 மணிக்கு இல்ல."

    def test_beats_times_tamil(self):
        a = beats.analyse(self.LINE, wpm=165, wpm_ta=120)
        self.assertEqual(a["total_words"], 10)
        self.assertGreater(a["total_seconds"], 4)

    def test_hook_reads_tamil(self):
        results, _, _, _ = hookscore.run(self.LINE)
        self.assertGreaterEqual(results["STAKES"][0], 70)
        self.assertGreaterEqual(results["ADDRESS"][0], 90)

    def test_english_hook_scores_unchanged(self):
        # The README's example ranking, from before the Tamil additions.
        for hook, score in [
            ("Nobody tells you that your first 30 reels are supposed to flop", 85.6),
            ("I lost $18,000 because of one missing contract.", 81.4),
            ("Hey guys, today I wanted to talk about content strategy", 9.6),
        ]:
            _, overall, _, _ = hookscore.run(hook)
            self.assertAlmostEqual(overall, score, places=1, msg=hook)

    def test_local_tamil_guide(self):
        a = local.analyse("சனிக்கிழமை காலை 5:40 மணிக்கு கடற்கரைக்கு போங்க. பஸ் ஸ்டாண்டில் "
                          "இருந்து 12 நிமிடம் நடந்து. அனுமதி இலவசம். டிப்ஸ்: வடக்கு பக்கம் கூட்டம் இருக்காது.")
        self.assertEqual((a["kind"], a["verdict"]), ("GUIDE", "READY"))


class Festivals(unittest.TestCase):
    def rows(self, *lines):
        cols = ["event", "date", "end", "where", "source", "checked", "lead", "note"]
        return [dict(zip(cols, l + ("",) * (len(cols) - len(l)))) for l in lines]

    def test_fixed_date_gets_five_posts(self):
        s = festivals.schedule(self.rows(("Christmas", "12-25")), dt.date(2026, 11, 1), 10)
        steps = [a["step"] for a in s["actions"]]
        self.assertEqual(steps, ["PLAN", "GUIDE", "STORY", "LIVE", "RECAP"])
        self.assertEqual(s["actions"][0]["date"], "2026-12-04")

    def test_moving_date_is_never_guessed(self):
        s = festivals.schedule(self.rows(("Pongal", "~01", "", "", "TN list")),
                               dt.date(2026, 12, 1), 8)
        self.assertEqual(s["actions"], [])
        self.assertIn("Confirm the 2027 date", s["todo"][0]["todo"])

    def test_confirmed_date_needs_checked(self):
        s = festivals.schedule(self.rows(("Carnival", "2027-01-10", "2027-01-12", "beach",
                                          "organiser")), dt.date(2026, 12, 1), 8)
        self.assertIn("RECAP", [a["step"] for a in s["actions"]])
        self.assertEqual([a["date"] for a in s["actions"] if a["step"] == "RECAP"], ["2027-01-13"])
        self.assertTrue(any("checked" in t["todo"] for t in s["todo"]))

    def test_starter_calendar_parses(self):
        path = os.path.join(ROOT, "..", "templates", "festivals.tsv")
        rows = festivals.read_calendar(path)
        self.assertGreater(len(rows), 25)
        s = festivals.schedule(rows, dt.date(2027, 1, 1), 52)
        self.assertFalse([t for t in s["todo"] if "use YYYY-MM-DD" in t["todo"]])


class TamilHumanizer(unittest.TestCase):
    FORMAL = ("புதுச்சேரி கடற்கரை மிகவும் அற்புதமான இடம் ஆகும். இது நகரின் மையத்தில் அமைந்துள்ளது.\n"
              "இன்று மாலை 6 மணிக்கு வாணவேடிக்கை நடக்கிறது. நீங்கள் அனைவரும் வாருங்கள்.\n"
              "இங்கே பார்க்கிங் இல்லை, ஆனால் பஸ் நிலையத்திலிருந்து நடந்து வரலாம்.\n"
              "நாங்கள் உங்களுக்காக காத்திருக்கிறோம்.\n")
    SPOKEN = ("இன்னைக்கு சாயங்காலம் 6 மணிக்கு பீச்ல வாணவேடிக்கை.\n"
              "பஸ் ஸ்டாண்ட்ல இருந்து நடந்தா 12 நிமிஷம் தான்.\n"
              "பார்க்கிங் இல்ல, அதனால வண்டிய மார்க்கெட் பக்கத்துல போட்டுட்டு நடந்து வாங்க.\n"
              "வடக்கு பக்கம் போனா கூட்டம் கம்மி, லைட்டும் நல்லா தெரியும்.\n"
              "நாங்க போன வருஷம் 5:45க்கே போயிட்டோம். நல்ல இடம் கிடைச்சுது.\n")

    def test_spoken_off_by_default(self):
        out, rep = humanize.humanize(self.FORMAL, LEX)
        self.assertIn("அமைந்துள்ளது", out)
        self.assertEqual(rep["tamil"], [])
        names = " ".join(f["name"] for f in rep["structures"])
        self.assertIn("அற்புதமான", names)
        self.assertIn("ஆகும்", names)

    def test_formal_to_spoken(self):
        out, _ = humanize.humanize(self.FORMAL, LEX, tamil_spoken=True)
        for word in ["ரொம்ப", "இருக்கு", "இன்னைக்கு", "நடக்குது", "நீங்க", "வாங்க",
                     "இங்க", "இல்ல", "ஆனா", "நாங்க", "காத்திருக்கோம்"]:
            self.assertIn(word, out)
        self.assertNotIn("நீங்கள்", out)

    def test_hashtags_untouched_in_tamil(self):
        out, _ = humanize.humanize("நீங்கள் வாருங்கள் #நீங்கள்", LEX, tamil_spoken=True)
        self.assertEqual(out.strip(), "நீங்க வாங்க #நீங்கள்")

    def test_detect_separates_spoken_from_formal(self):
        _, spoken_score, verdict = detect.run(self.SPOKEN, LEX)
        _, formal_score, _ = detect.run(self.FORMAL, LEX)
        self.assertEqual(verdict, "PASS")
        self.assertGreater(spoken_score - formal_score, 40)

    def test_english_unchanged(self):
        out, _ = humanize.humanize("We leverage tools \u2014 it works.", LEX, tamil_spoken=True)
        self.assertEqual(out.strip(), "We use tools, it works.")


class DailyStory(unittest.TestCase):
    CAL = os.path.join(ROOT, "..", "templates", "festivals.tsv")

    def minutes(self, t):
        return t.hour * 60 + t.minute

    def test_sun_times_match_known_values(self):
        # Chennai, 21 June: about 05:43 and 18:37 IST.
        rise, sset = daily.sun_times(dt.date(2026, 6, 21), 13.08, 80.27, 5.5)
        self.assertLess(abs(self.minutes(rise) - (5 * 60 + 43)), 3)
        self.assertLess(abs(self.minutes(sset) - (18 * 60 + 37)), 3)

    def test_five_frames_and_countdown(self):
        s = daily.build(dt.date(2026, 12, 26), 11.93, 79.83, place="Puducherry",
                        calendar=self.CAL)
        self.assertEqual([f["role"] for f in s["frames"]],
                         ["OPEN", "TODAY", "HEADS UP", "ASK", "CLOSE"])
        self.assertEqual(s["frames"][3]["sticker"], "countdown")
        self.assertIn("New Year in 6 days", s["frames"][3]["text"])
        self.assertTrue(s["ad_day"])          # a Saturday

    def test_event_today_and_no_ad_on_weekday(self):
        s = daily.build(dt.date(2026, 12, 23), 11.93, 79.83, calendar=self.CAL, lang="en")
        self.assertFalse(s["ad_day"])         # a Wednesday
        self.assertIsNone(s["frames"][4]["sticker"])
        s = daily.build(dt.date(2026, 12, 25), 11.93, 79.83, calendar=self.CAL, lang="ta")
        self.assertIn("இன்னைக்கு: கிறிஸ்துமஸ்", s["frames"][1]["text"])

    def test_weather_is_never_guessed(self):
        s = daily.build(dt.date(2027, 3, 3), 11.93, 79.83)
        self.assertTrue(all("{{" in t for t in s["frames"][2]["text"]))
        self.assertGreater(s["to_fill"], 0)


class Replies(unittest.TestCase):
    def one(self, text, keyword=None):
        i = langsort.analyse(text, keyword)["items"][0]
        return i["lang"], i["bucket"]

    def test_languages(self):
        self.assertEqual(self.one("room irukka 25th ku? 2 people"), ("TANGLISH", "LEAD"))
        self.assertEqual(self.one("எவ்வளவு ரேட்?"), ("TAMIL", "LEAD"))
        self.assertEqual(self.one("How much for a family room?"), ("ENGLISH", "LEAD"))
        self.assertEqual(self.one("Beach-ku epdi pogalam? பஸ் இருக்கா?")[0], "MIXED")
        self.assertEqual(self.one("🔥🔥"), ("EMOJI", "SUPPORT"))

    def test_complaint_beats_lead(self):
        self.assertEqual(self.one("room romba dirty ah irundhuchu, worst experience"),
                         ("TANGLISH", "COMPLAINT"))
        self.assertEqual(self.one("ரூம் ரொம்ப மோசம்")[1], "COMPLAINT")

    def test_questions_support_noise_keyword(self):
        self.assertEqual(self.one("bus stand la irundhu epdi varanum?"), ("TANGLISH", "QUESTION"))
        self.assertEqual(self.one("பீச்சுக்கு எப்படி போறது?"), ("TAMIL", "QUESTION"))
        self.assertEqual(self.one("Semma view bro 😍"), ("TANGLISH", "SUPPORT"))
        self.assertEqual(self.one("அருமை!"), ("TAMIL", "SUPPORT"))
        self.assertEqual(self.one("Check my page https://x.co")[1], "NOISE")
        self.assertEqual(self.one("@vino: GUIDE", keyword="GUIDE")[1], "KEYWORD")

    def test_order_and_handles(self):
        a = langsort.analyse("@a: nice\n@b: worst stay, dirty\n@c: room evlo?")
        self.assertEqual([i["handle"] for i in a["items"]], ["@b", "@c", "@a"])


class GuideVsOffer(unittest.TestCase):
    HEAD = "date\ttype\treach\tsaves\tshares\tdms\tbookings\tcaption\n"

    def run_tsv(self, body):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "posts.tsv")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(self.HEAD + body)
            return mix.analyse(mix.read_posts(p))

    def test_per_reach_and_totals(self):
        guides = "".join(f"d\tguide\t10K\t300\t80\t10\t2\t\n" for _ in range(6))
        offers = "".join(f"d\toffer\t2,000\t10\t2\t6\t1\t\n" for _ in range(5))
        a = self.run_tsv(guides + offers)
        f = {x["metric"]: x for x in a["findings"]}
        self.assertTrue(f["saves"]["lead"].startswith("guides"))
        self.assertTrue(f["bookings"]["lead"].startswith("offers"))   # 0.5 vs 0.2 per 1k
        self.assertEqual((a["guide"]["bookings"]["total"], a["offer"]["bookings"]["total"]), (12, 5))
        self.assertIn("guides fill the funnel", a["notes"][0])

    def test_blank_bookings_are_not_zero(self):
        a = self.run_tsv("d\tguide\t1000\t10\t1\t1\t\t\nd\toffer\t1000\t1\t0\t1\t1\t\n")
        self.assertEqual(a["guide"]["bookings"]["n"], 0)
        self.assertFalse([x for x in a["findings"] if x["metric"] == "bookings"])

    def test_small_samples_say_so_and_caption_classifies(self):
        a = self.run_tsv("d\t\t1000\t10\t1\t1\t\tBook now! 20% off our rooms. DM us to book.\n"
                         "d\tguide\t1.2K\t10\t1\t1\t\t\n")
        self.assertEqual(a["offer"]["n"], 1)
        self.assertIn("too few", a["findings"][0]["confidence"])
        self.assertTrue(any("typed from the caption" in n for n in a["notes"]))


if __name__ == "__main__":
    unittest.main()
