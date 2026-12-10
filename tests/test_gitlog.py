"""覆盖 tag 区间推断与 git log 解析。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from release_notes_gen.gitlog import (
    _RECORD_SEP,
    _UNIT_SEP,
    GitError,
    list_tags,
    parse_log,
    read_commits,
    ref_date,
    resolve_range,
    run_git,
)

try:  # 兼容 `python -m unittest tests.test_gitlog` 与 `discover -s tests` 两种运行方式
    from ._repo import build_repo
except ImportError:
    from _repo import build_repo


class GitRepoTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = build_repo(tmp.name)


class TagTests(GitRepoTestCase):
    def test_list_tags_newest_first(self):
        self.assertEqual(list_tags(self.repo), ["v0.2.0", "v0.1.0"])


class RangeTests(GitRepoTestCase):
    def test_omitting_both_uses_last_two_tags(self):
        r = resolve_range(self.repo)
        self.assertEqual(r.from_ref, "v0.1.0")
        self.assertEqual(r.to_ref, "v0.2.0")
        self.assertEqual(r.version, "v0.2.0")
        self.assertEqual(r.revision, "v0.1.0..v0.2.0")

    def test_explicit_from_and_to(self):
        r = resolve_range(self.repo, "v0.1.0", "v0.2.0")
        self.assertEqual(r.revision, "v0.1.0..v0.2.0")
        self.assertEqual(r.version, "v0.2.0")

    def test_only_from_given(self):
        r = resolve_range(self.repo, from_ref="v0.1.0")
        self.assertEqual(r.from_ref, "v0.1.0")
        self.assertEqual(r.to_ref, "v0.2.0")

    def test_only_to_given(self):
        r = resolve_range(self.repo, to_ref="v0.2.0")
        self.assertEqual(r.from_ref, "v0.1.0")
        self.assertEqual(r.to_ref, "v0.2.0")

    def test_explicit_version_overrides(self):
        r = resolve_range(self.repo, version="1.0.0-rc1")
        self.assertEqual(r.version, "1.0.0-rc1")

    def test_to_head_is_unreleased(self):
        r = resolve_range(self.repo, to_ref="HEAD")
        self.assertEqual(r.to_ref, "HEAD")
        self.assertEqual(r.from_ref, "v0.2.0")
        self.assertEqual(r.version, "Unreleased")
        self.assertEqual(r.revision, "v0.2.0..HEAD")

    def test_tags_snapshot(self):
        self.assertEqual(resolve_range(self.repo).tags, ("v0.2.0", "v0.1.0"))


class ReadCommitsTests(GitRepoTestCase):
    def test_range_contains_exactly_expected_commits(self):
        commits = read_commits(self.repo, resolve_range(self.repo))
        subjects = [c.subject for c in commits]
        self.assertEqual(len(commits), 9)
        self.assertIn("feat(api): add pagination", subjects)
        self.assertIn("chore(deps): drop unused vendored file", subjects)
        self.assertNotIn("feat: add login endpoint", subjects)  # 属于 v0.1.0 之前
        self.assertNotIn("docs: fix a typo", subjects)  # 属于 v0.2.0 之后
        self.assertTrue(all(len(c.sha) == 40 for c in commits))
        self.assertTrue(all(7 <= len(c.short_sha) <= 12 for c in commits))

    def test_breaking_commit_is_flagged(self):
        commits = read_commits(self.repo, resolve_range(self.repo))
        breaking = [c for c in commits if c.breaking]
        self.assertEqual(len(breaking), 1)
        self.assertIn("feat!", breaking[0].subject)

    def test_head_after_tag_has_only_new_commits(self):
        commits = read_commits(self.repo, resolve_range(self.repo, to_ref="HEAD"))
        self.assertEqual(len(commits), 1)
        self.assertEqual(commits[0].subject, "docs: fix a typo")

    def test_explicit_range_equals_default(self):
        a = read_commits(self.repo, resolve_range(self.repo))
        b = read_commits(self.repo, resolve_range(self.repo, "v0.1.0", "v0.2.0"))
        self.assertEqual([c.sha for c in a], [c.sha for c in b])

    def test_ref_date_format(self):
        self.assertRegex(ref_date(self.repo, "v0.2.0"), r"^\d{4}-\d{2}-\d{2}$")

    def test_bad_ref_raises_git_error(self):
        with self.assertRaises(GitError):
            run_git(self.repo, ["rev-parse", "no-such-ref^{commit}"])


class ParseLogTests(unittest.TestCase):
    def test_multiline_body_and_two_records(self):
        sep = _UNIT_SEP
        raw = (
            f"A{sep}a1b2c3d{sep}feat: one{sep}line1\nline2{_RECORD_SEP}\n"
            f"B{sep}b2c3d4e{sep}fix: two{sep}{_RECORD_SEP}\n"
        )
        commits = parse_log(raw)
        self.assertEqual(len(commits), 2)
        self.assertEqual(commits[0].subject, "feat: one")
        self.assertEqual(commits[0].body, "line1\nline2")
        self.assertEqual(commits[0].short_sha, "a1b2c3d")
        self.assertEqual(commits[1].subject, "fix: two")

    def test_empty_output(self):
        self.assertEqual(parse_log(""), [])


class NoTagRepoTests(unittest.TestCase):
    def test_no_tags_falls_back_to_full_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = build_repo(
                Path(tmp) / "repo",
                history=(("feat: one", 1, None), ("fix: two", 2, None)),
            )
            r = resolve_range(repo)
            self.assertIsNone(r.from_ref)
            self.assertEqual(r.to_ref, "HEAD")
            self.assertEqual(r.version, "Unreleased")
            self.assertEqual(r.revision, "HEAD")
            commits = read_commits(repo, r)
            self.assertEqual(len(commits), 2)


if __name__ == "__main__":
    unittest.main()
