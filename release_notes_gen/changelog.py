"""CHANGELOG.md 的幂等写入。

约定：新版本条目插入到版本列表最顶部（首个 ``## `` 标题之前），
遵循 Keep a Changelog 的时间倒序惯例；同一版本号已存在时不重复写入。
"""

from __future__ import annotations

import re
from pathlib import Path

CHANGELOG_HEADER = (
    "# Changelog\n"
    "\n"
    "All notable changes to this project will be documented in this file.\n"
    "\n"
    "The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),\n"
    "and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).\n"
)

_FIRST_SECTION_RE = re.compile(r"^##[ \t]+.*$", re.MULTILINE)


def version_present(text: str, version: str) -> bool:
    """判断文本中是否已存在该版本标题。

    兼容 ``## v0.2.0``、``## [v0.2.0] - 2026-01-01``、``### v0.2.0`` 等写法，
    且不会把 ``v0.2.0`` 误判为 ``v0.2.0-rc1`` 的前缀。
    """
    pattern = re.compile(
        r"^#{2,3}[ \t]+\[?" + re.escape(version) + r"\]?(?:[ \t]|\]|\)|$)",
        re.MULTILINE,
    )
    return pattern.search(text) is not None


def prepend_version(path: str | Path, version: str, section: str) -> bool:
    """把 ``section`` 写入 CHANGELOG；返回是否真的发生了写入。

    * 文件不存在：创建并写入标准头部 + 版本段落。
    * 文件已含该版本：返回 ``False``，文件内容保持不变（幂等）。
    * 文件不含该版本：把版本段落插到首个 ``##`` 标题之前；若没有
      ``##`` 标题，则追加到文件末尾。
    """
    target = Path(path)
    text = target.read_text(encoding="utf-8") if target.exists() else ""

    if version_present(text, version):
        return False

    block = section.rstrip() + "\n"
    if not text.strip():
        new_text = CHANGELOG_HEADER + "\n" + block
    else:
        match = _FIRST_SECTION_RE.search(text)
        if match:
            new_text = text[: match.start()] + block + "\n" + text[match.start() :]
        else:
            new_text = text.rstrip() + "\n\n" + block

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(new_text, encoding="utf-8")
    return True
