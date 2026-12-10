"""CLI 端到端冒烟：输出文件、区间、CHANGELOG 幂等追加。"""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from release_notes_gen.cli import main

try:  # 兼容 `python -m unittest tests.test_cli` 与 `discover -s tests` 两种运行方式
    from ._repo import build_repo
except ImportError:
    from _repo import build_repo


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = build_repo(self.root / "repo")
        self.output = self.root / "out" / "RELEASE_NOTES.md"
        self.changelog = self.root / "CHANGELOG.md"

    def run_cli(self, *extra: str):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(["--repo", str(self.repo), *extra])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_default_outputs_markdown_to_stdout(self):
        code, out, _err = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("Release Notes — v0.2.0", out)
        self.assertIn("## Features", out)
        self.assertIn("`v0.1.0` → `v0.2.0`", out)

    def test_output_file(self):
        code, out, err = self.run_cli("--output", str(self.output), "--format", "markdown")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        self.assertTrue(self.output.exists())
        self.assertIn("## Features", self.output.read_text(encoding="utf-8"))
        self.assertIn("已写入", err)

    def test_explicit_range(self):
        code, out, _err = self.run_cli("--from", "v0.1.0", "--to", "v0.2.0")
        self.assertEqual(code, 0)
        self.assertIn("9 commits", out)
        self.assertIn("feat(api): add pagination", out)

    def test_custom_version_and_title(self):
        code, _out, _err = self.run_cli(
            "--version", "v9.9.9", "--title", "Big Release",
            "--changelog", str(self.changelog),
        )
        self.assertEqual(code, 0)
        self.assertIn("## [v9.9.9]", self.changelog.read_text(encoding="utf-8"))

        code2, out2, _err2 = self.run_cli("--title", "Big Release")
        self.assertEqual(code2, 0)
        self.assertIn("# Big Release", out2)

    def test_changelog_append_twice_is_idempotent(self):
        args = ("--changelog", str(self.changelog))
        code1, out1, err1 = self.run_cli(*args)
        self.assertEqual(code1, 0)
        self.assertEqual(out1, "")
        self.assertIn("已追加", err1)
        first = self.changelog.read_text(encoding="utf-8")
        self.assertIn("## [v0.2.0]", first)

        code2, _out2, err2 = self.run_cli(*args)
        self.assertEqual(code2, 0)
        self.assertIn("跳过", err2)
        second = self.changelog.read_text(encoding="utf-8")
        self.assertEqual(first, second)
        self.assertEqual(second.count("## [v0.2.0]"), 1)

    def test_output_and_changelog_together(self):
        code, out, _err = self.run_cli(
            "--output", str(self.output), "--changelog", str(self.changelog)
        )
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        self.assertTrue(self.output.exists())
        self.assertTrue(self.changelog.exists())

    def test_invalid_repo_returns_error_code(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(["--repo", str(self.root / "not-a-repo")])
        self.assertEqual(code, 2)
        self.assertIn("错误", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
