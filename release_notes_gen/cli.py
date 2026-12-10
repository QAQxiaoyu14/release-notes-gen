"""release-notes-gen 命令行入口。"""

from __future__ import annotations

import argparse
import sys
from datetime import date as _date
from pathlib import Path
from typing import Sequence

from . import __version__
from .changelog import prepend_version
from .gitlog import GitError, read_commits, ref_date, resolve_range
from .render import render_changelog_section, render_markdown

RENDERERS = {"markdown": render_markdown}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="release-notes-gen",
        description=(
            "从 git 历史中的 Conventional Commits 生成 Markdown Release Notes / CHANGELOG。"
            "仅使用 Python 标准库，无外部 API、无模型、无需 API Key。"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例:\n"
            "  release-notes-gen\n"
            "  release-notes-gen --from v0.1.0 --to v0.2.0\n"
            "  release-notes-gen --repo /path/to/repo --output RELEASE_NOTES.md\n"
            "  release-notes-gen --to v0.2.0 --changelog\n"
        ),
    )
    parser.add_argument(
        "--repo", default=".", metavar="PATH",
        help="git 仓库路径（默认：当前目录）",
    )
    parser.add_argument(
        "--from", dest="from_ref", metavar="REF",
        help="区间起点（不含）；省略时自动取上一个 tag",
    )
    parser.add_argument(
        "--to", dest="to_ref", metavar="REF",
        help="区间终点（含）；省略时自动取最近 tag",
    )
    parser.add_argument(
        "--version", metavar="VERSION",
        help="本次发布的版本号标签（默认取 --to 的 tag 名，否则 Unreleased）",
    )
    parser.add_argument("--title", help="自定义 Release Notes 标题")
    parser.add_argument(
        "--date", metavar="YYYY-MM-DD",
        help="发布日期（默认取 --to 提交日期，失败则用今天）",
    )
    parser.add_argument(
        "--format", choices=sorted(RENDERERS), default="markdown",
        help="输出格式（当前仅支持 markdown，默认 markdown）",
    )
    parser.add_argument(
        "--output", metavar="FILE",
        help="把 Release Notes 写入指定文件；未指定时输出到 stdout",
    )
    parser.add_argument(
        "--changelog", nargs="?", const="CHANGELOG.md", metavar="FILE",
        help="把该版本追加到 CHANGELOG.md（幂等；可指定文件路径）",
    )
    parser.add_argument(
        "-V", "--tool-version", action="version",
        version=f"%(prog)s {__version__}",
        help="打印工具版本并退出",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        commit_range = resolve_range(args.repo, args.from_ref, args.to_ref, args.version)
        commits = read_commits(args.repo, commit_range)
        release_date = (
            args.date
            or ref_date(args.repo, commit_range.to_ref)
            or _date.today().isoformat()
        )
    except GitError as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 2

    renderer = RENDERERS[args.format]
    notes = renderer(
        commits,
        version=commit_range.version,
        commit_range=commit_range,
        date=release_date,
        title=args.title,
    )

    wrote_something = False
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(notes, encoding="utf-8")
        print(f"✓ Release Notes 已写入: {output_path}", file=sys.stderr)
        wrote_something = True

    if args.changelog is not None:
        changelog_path = Path(args.changelog)
        section = render_changelog_section(
            commits,
            version=commit_range.version,
            commit_range=commit_range,
            date=release_date,
        )
        changed = prepend_version(changelog_path, commit_range.version, section)
        if changed:
            print(f"✓ 版本 {commit_range.version} 已追加到 {changelog_path}", file=sys.stderr)
        else:
            print(
                f"↷ {changelog_path} 已包含版本 {commit_range.version}，跳过（幂等）",
                file=sys.stderr,
            )
        wrote_something = True

    if not wrote_something:
        sys.stdout.write(notes)
    return 0
