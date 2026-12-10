"""覆盖 Markdown 渲染。"""

from __future__ import annotations

import unittest

from release_notes_gen.commits import parse_commit
from release_notes_gen.gitlog import CommitRange
from release_notes_gen.render import render_changelog_section, render_markdown, render_sections


def commit(subject: str, short: str = "a1b2c3d", body: str = ""):
    return parse_commit("f" * 40, short, subject, body)


def range_v010_v020() -> CommitRange:
    return CommitRange(from_ref="v0.1.0", to_ref="v0.2.0", version="v0.2.0", tags=())


class RenderMarkdownTests(unittest.TestCase):
    def test_short_hash_subject_and_groups(self):
        commits = [commit("feat: add login"), commit("fix(parser): handle empty", "b2c3d4e")]
        text = render_markdown(
            commits, version="v0.2.0", commit_range=range_v010_v020(), date="2026-12-10"
        )
        self.assertIn("# Release Notes — v0.2.0", text)
        self.assertIn("`a1b2c3d` feat: add login", text)
        self.assertIn("`b2c3d4e` fix(parser): handle empty", text)
        self.assertIn("## Features", text)
        self.assertIn("## Bug Fixes", text)
        self.assertIn("2 commits", text)
        self.assertIn("`v0.1.0` → `v0.2.0`", text)
        self.assertIn("2026-12-10", text)
        self.assertTrue(text.endswith("\n"))

    def test_group_order(self):
        commits = [commit("chore: tidy"), commit("feat: one"), commit("fix: two")]
        text = render_markdown(commits, version="v1.0.0")
        self.assertLess(text.index("## Features"), text.index("## Bug Fixes"))
        self.assertLess(text.index("## Bug Fixes"), text.index("## Chores"))

    def test_custom_title(self):
        text = render_markdown([commit("feat: one")], version="v0.2.0", title="My Release")
        self.assertIn("# My Release", text)
        self.assertNotIn("# Release Notes", text)

    def test_breaking_marker(self):
        text = render_markdown([commit("feat!: drop legacy config")], version="v0.2.0")
        self.assertIn("**BREAKING CHANGE**", text)

    def test_breaking_footer_note(self):
        c = commit("refactor: split", body="BREAKING CHANGE: config key renamed")
        text = render_markdown([c], version="v0.2.0")
        self.assertIn("config key renamed", text)

    def test_empty_commits(self):
        text = render_markdown([], version="v0.2.0")
        self.assertIn("0 commits", text)
        self.assertIn("No commits found", text)

    def test_unknown_type_goes_to_other(self):
        text = render_markdown([commit("random wip")], version="v0.2.0")
        self.assertIn("## Other Changes", text)


class RenderSectionsTests(unittest.TestCase):
    def test_heading_level(self):
        text = render_sections([commit("feat: one")], level=3)
        self.assertTrue(text.startswith("### Features"))
        self.assertNotRegex(text, r"(?m)^## Features")


class RenderChangelogSectionTests(unittest.TestCase):
    def test_h2_version_and_h3_groups(self):
        text = render_changelog_section(
            [commit("feat: add login")], version="v0.2.0", date="2026-12-10"
        )
        self.assertIn("## [v0.2.0] - 2026-12-10", text)
        self.assertIn("### Features", text)
        self.assertIn("`a1b2c3d`", text)
        self.assertTrue(text.endswith("\n"))

    def test_scope_line(self):
        text = render_changelog_section(
            [commit("feat: one")], version="v0.2.0", commit_range=range_v010_v020()
        )
        self.assertIn("`v0.1.0` → `v0.2.0`", text)


if __name__ == "__main__":
    unittest.main()
