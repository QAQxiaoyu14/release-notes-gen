"""Conventional Commits 的解析、规范化与分组。

参考 https://www.conventionalcommits.org/ 的 1.0.0 规范：

    <type>[optional scope][!]: <description>

    [optional body]

    [optional footer(s)]

本模块只做纯字符串处理，不调用任何外部服务、不依赖任何模型。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

# 分组顺序即 Release Notes 中的章节顺序。
SECTIONS: tuple[tuple[str, str], ...] = (
    ("feat", "Features"),
    ("fix", "Bug Fixes"),
    ("perf", "Performance Improvements"),
    ("refactor", "Code Refactoring"),
    ("docs", "Documentation"),
    ("test", "Tests"),
    ("build", "Build System"),
    ("ci", "Continuous Integration"),
    ("chore", "Chores"),
    ("style", "Styles"),
    ("revert", "Reverts"),
)

OTHER_SECTION = "Other Changes"
OTHER_KEY = "other"

# <type>[(<scope>)][!]: <description>
_HEADER_RE = re.compile(
    r"^(?P<type>[A-Za-z][A-Za-z0-9_-]*)"
    r"(?:\((?P<scope>[^)\r\n]+)\))?"
    r"(?P<bang>!)?"
    r":[ \t]*(?P<description>\S.*)$"
)

# footer 里的 BREAKING CHANGE: <说明>
_BREAKING_FOOTER_RE = re.compile(
    r"^[ \t]*BREAKING[ -]CHANGE[ \t]*:[ \t]*(?P<note>\S.*)$",
    re.MULTILINE | re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class Commit:
    """一条 git 提交记录（已尝试按 Conventional Commits 解析）。"""

    sha: str
    short_sha: str
    subject: str
    body: str = ""
    type: str = ""
    scope: str = ""
    description: str = ""
    breaking: bool = False
    breaking_note: str = ""
    conventional: bool = False

    @property
    def group_key(self) -> str:
        """分组键：规范提交用 type，其余统一归入 ``other``。"""
        return self.type if self.conventional else OTHER_KEY


def parse_commit(sha: str, short_sha: str, subject: str, body: str = "") -> Commit:
    """把一条 git 记录解析成 :class:`Commit`。

    非 Conventional Commits 风格的提交不会被丢弃，而是标记
    ``conventional=False`` 并归入 "Other Changes"，保证历史不丢失。
    """
    subject = subject.strip()
    body = body.strip()
    match = _HEADER_RE.match(subject)
    if not match:
        return Commit(
            sha=sha,
            short_sha=short_sha,
            subject=subject,
            body=body,
            description=subject,
        )

    ctype = match.group("type").lower()
    scope = (match.group("scope") or "").strip()
    description = match.group("description").strip()
    breaking = match.group("bang") is not None

    footer = _BREAKING_FOOTER_RE.search(body)
    breaking_note = ""
    if footer:
        breaking = True
        breaking_note = footer.group("note").strip()

    return Commit(
        sha=sha,
        short_sha=short_sha,
        subject=subject,
        body=body,
        type=ctype,
        scope=scope,
        description=description,
        breaking=breaking,
        breaking_note=breaking_note,
        conventional=True,
    )


def group_commits(commits: Iterable[Commit]) -> list[tuple[str, str, list[Commit]]]:
    """按 type 分组，返回 ``[(章节标题, 分组键, 提交列表), ...]``。

    章节顺序遵循 :data:`SECTIONS`；未知类型与非规范提交归入末尾的
    "Other Changes"。空分组不出现在结果中。
    """
    buckets: dict[str, list[Commit]] = {key: [] for key, _ in SECTIONS}
    other: list[Commit] = []
    for commit in commits:
        bucket = buckets.get(commit.group_key)
        if bucket is None:
            other.append(commit)
        else:
            bucket.append(commit)

    result: list[tuple[str, str, list[Commit]]] = [
        (title, key, buckets[key]) for key, title in SECTIONS if buckets[key]
    ]
    if other:
        result.append((OTHER_SECTION, OTHER_KEY, other))
    return result
