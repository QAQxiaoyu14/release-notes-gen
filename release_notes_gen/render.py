"""把提交渲染成 Markdown Release Notes / CHANGELOG 版本段落。"""

from __future__ import annotations

from typing import Iterable

from .commits import Commit, group_commits
from .gitlog import CommitRange

FOOTER = "_Generated with release-notes-gen · Python standard library only · no API key._"


def _scope_line(commit_range: CommitRange | None) -> str:
    if commit_range is None:
        return ""
    if commit_range.from_ref:
        return f"`{commit_range.from_ref}` → `{commit_range.to_ref}`"
    return f"up to `{commit_range.to_ref}`"


def render_sections(commits: Iterable[Commit], *, level: int = 2) -> str:
    """渲染分组正文（不含最外层标题），返回以换行结尾的字符串。"""
    groups = group_commits(commits)
    if not groups:
        return "_No commits found in this range._\n"

    hashes = "#" * level
    lines: list[str] = []
    for title, _key, items in groups:
        lines.append(f"{hashes} {title}")
        lines.append("")
        for commit in items:
            entry = f"- `{commit.short_sha}` {commit.subject}"
            if commit.breaking:
                entry += " — **BREAKING CHANGE**"
            lines.append(entry)
            if commit.breaking_note:
                lines.append(f"  - {commit.breaking_note}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_markdown(
    commits: Iterable[Commit],
    *,
    version: str,
    commit_range: CommitRange | None = None,
    date: str = "",
    title: str | None = None,
) -> str:
    """渲染一份独立的 Release Notes（Markdown）。"""
    commits = list(commits)
    heading = title or f"Release Notes — {version}"
    meta: list[str] = []
    scope = _scope_line(commit_range)
    if scope:
        meta.append(scope)
    meta.append(f"{len(commits)} commits")
    if date:
        meta.append(date)

    parts = [
        f"# {heading}",
        "",
        "> " + " · ".join(meta),
        "",
        render_sections(commits, level=2).rstrip(),
        "",
        "---",
        "",
        FOOTER,
        "",
    ]
    return "\n".join(parts)


def render_changelog_section(
    commits: Iterable[Commit],
    *,
    version: str,
    commit_range: CommitRange | None = None,
    date: str = "",
) -> str:
    """渲染可插入 CHANGELOG.md 的版本段落（``## [version]`` + ``### 分组``）。"""
    heading = f"## [{version}]" + (f" - {date}" if date else "")
    lines = [heading, ""]
    scope = _scope_line(commit_range)
    if scope:
        lines += [f"> Changes in {scope}", ""]
    lines += [render_sections(commits, level=3).rstrip(), ""]
    return "\n".join(lines)
