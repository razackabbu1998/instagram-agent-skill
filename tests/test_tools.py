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
        _, overall, _, _ = hookscore.run("I lost $18,000 because of one missing contract.")
        self.assertAlmostEqual(overall, 81.4, places=1)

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


if __name__ == "__main__":
    unittest.main()
