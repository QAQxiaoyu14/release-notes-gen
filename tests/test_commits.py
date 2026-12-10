"""覆盖 Conventional Commits 解析与分组。"""

from __future__ import annotations

import unittest

from release_notes_gen.commits import (
    OTHER_SECTION,
    OTHER_KEY,
    SECTIONS,
    group_commits,
    parse_commit,
)

_SHA = "a" * 40


def commit(subject: str, short: str = "a1b2c3d", body: str = ""):
    return parse_commit(_SHA, short, subject, body)


class ParseCommitTests(unittest.TestCase):
    def test_plain_type(self):
        c = commit("feat: add login")
        self.assertTrue(c.conventional)
        self.assertEqual(c.type, "feat")
        self.assertEqual(c.scope, "")
        self.assertEqual(c.description, "add login")
        self.assertFalse(c.breaking)
        self.assertEqual(c.group_key, "feat")

    def test_scope(self):
        c = commit("fix(parser): handle empty input")
        self.assertEqual((c.type, c.scope, c.description), ("fix", "parser", "handle empty input"))

    def test_bang_marks_breaking(self):
        c = commit("feat(api)!: change response shape")
        self.assertTrue(c.breaking)
        self.assertEqual(c.type, "feat")
        self.assertEqual(c.scope, "api")

    def test_breaking_footer(self):
        c = commit(
            "refactor: split module",
            body="Some body text.\n\nBREAKING CHANGE: config key renamed",
        )
        self.assertTrue(c.breaking)
        self.assertEqual(c.breaking_note, "config key renamed")

    def test_type_is_case_normalized(self):
        self.assertEqual(commit("Feat: uppercase type").type, "feat")

    def test_no_space_after_colon_still_parsed(self):
        c = commit("chore:no space")
        self.assertTrue(c.conventional)
        self.assertEqual(c.description, "no space")

    def test_non_conventional_commit_is_kept(self):
        c = commit("random wip commit")
        self.assertFalse(c.conventional)
        self.assertEqual(c.group_key, OTHER_KEY)
        self.assertEqual(c.description, "random wip commit")

    def test_empty_subject_does_not_crash(self):
        c = commit("")
        self.assertFalse(c.conventional)

    def test_subject_and_body_are_stripped(self):
        c = commit("  feat: padded  ", body="  body line  ")
        self.assertEqual(c.subject, "feat: padded")
        self.assertEqual(c.body, "body line")
        self.assertEqual(c.description, "padded")


class GroupCommitsTests(unittest.TestCase):
    def test_order_and_grouping(self):
        commits = [
            commit("chore: tidy"),
            commit("feat: one"),
            commit("fix: two"),
            commit("docs: three"),
            commit("feat: four"),
            commit("wip: unknown type"),
        ]
        groups = group_commits(commits)
        titles = [title for title, _key, _items in groups]
        self.assertEqual(
            titles,
            ["Features", "Bug Fixes", "Documentation", "Chores", OTHER_SECTION],
        )
        by_title = {title: items for title, _key, items in groups}
        self.assertEqual([c.description for c in by_title["Features"]], ["one", "four"])
        self.assertEqual(by_title[OTHER_SECTION][0].subject, "wip: unknown type")

    def test_all_requested_types_present_and_ordered(self):
        subjects = [f"{t}: message" for t in ("feat", "fix", "docs", "perf", "refactor", "test", "chore")]
        groups = group_commits([commit(s) for s in subjects])
        keys = [key for _title, key, _items in groups]
        self.assertEqual(keys, ["feat", "fix", "perf", "refactor", "docs", "test", "chore"])

    def test_empty_input(self):
        self.assertEqual(group_commits([]), [])

    def test_sections_table_is_well_formed(self):
        self.assertEqual(len(SECTIONS), len({key for key, _ in SECTIONS}))
        self.assertTrue(all(title for _key, title in SECTIONS))


if __name__ == "__main__":
    unittest.main()
