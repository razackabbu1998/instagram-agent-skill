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


if __name__ == "__main__":
    unittest.main()
