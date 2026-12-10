"""覆盖 CHANGELOG.md 幂等追加。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from release_notes_gen.changelog import CHANGELOG_HEADER, prepend_version, version_present
from release_notes_gen.commits import parse_commit
from release_notes_gen.render import render_changelog_section


def section(version: str, subject: str = "feat: add login") -> str:
    return render_changelog_section(
        [parse_commit("a" * 40, "a1b2c3d", subject)],
        version=version,
        date="2026-12-10",
    )


class VersionPresentTests(unittest.TestCase):
    def test_plain_heading(self):
        self.assertTrue(version_present("## v0.2.0\n", "v0.2.0"))

    def test_bracket_heading_with_date(self):
        self.assertTrue(version_present("## [v0.2.0] - 2026-12-10\n", "v0.2.0"))

    def test_level_three_heading(self):
        self.assertTrue(version_present("### v0.2.0 (2026-12-10)\n", "v0.2.0"))

    def test_prefix_is_not_a_match(self):
        self.assertFalse(version_present("## v0.2.0-rc1\n", "v0.2.0"))

    def test_absent(self):
        self.assertFalse(version_present(CHANGELOG_HEADER, "v0.2.0"))


class PrependVersionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "CHANGELOG.md"

    def test_creates_file_with_header(self):
        self.assertFalse(self.path.exists())
        self.assertTrue(prepend_version(self.path, "v0.2.0", section("v0.2.0")))
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("# Changelog", text)
        self.assertIn("## [v0.2.0] - 2026-12-10", text)
        self.assertIn("`a1b2c3d` feat: add login", text)

    def test_second_call_is_noop(self):
        prepend_version(self.path, "v0.2.0", section("v0.2.0"))
        before = self.path.read_text(encoding="utf-8")
        self.assertFalse(prepend_version(self.path, "v0.2.0", section("v0.2.0")))
        after = self.path.read_text(encoding="utf-8")
        self.assertEqual(before, after)
        self.assertEqual(after.count("## [v0.2.0]"), 1)

    def test_third_call_after_other_version_still_noop(self):
        prepend_version(self.path, "v0.2.0", section("v0.2.0"))
        prepend_version(self.path, "v0.3.0", section("v0.3.0"))
        before = self.path.read_text(encoding="utf-8")
        self.assertFalse(prepend_version(self.path, "v0.2.0", section("v0.2.0")))
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)

    def test_newer_version_is_inserted_on_top(self):
        prepend_version(self.path, "v0.1.0", section("v0.1.0", "chore: init"))
        prepend_version(self.path, "v0.2.0", section("v0.2.0"))
        text = self.path.read_text(encoding="utf-8")
        self.assertLess(text.index("## [v0.2.0]"), text.index("## [v0.1.0]"))
        self.assertEqual(text.count("## ["), 2)

    def test_existing_header_only_file(self):
        self.path.write_text("# My Changelog\n\nIntro text.\n", encoding="utf-8")
        self.assertTrue(prepend_version(self.path, "v0.2.0", section("v0.2.0")))
        text = self.path.read_text(encoding="utf-8")
        self.assertIn("# My Changelog", text)
        self.assertIn("## [v0.2.0]", text)
        self.assertEqual(text.count("## [v0.2.0]"), 1)


if __name__ == "__main__":
    unittest.main()
