"""测试辅助：在临时目录里构造一个带固定日期与 tag 的 git 仓库。

固定 committer date 保证 ``git for-each-ref --sort=-creatordate`` 的顺序稳定，
避免同一秒内创建的多个 tag 造成测试 flaky。
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

# (提交标题, 第几天, 打在该提交上的 tag 或 None)
HISTORY: tuple[tuple[str, int, str | None], ...] = (
    ("chore: initial project scaffold", 1, None),
    ("feat: add login endpoint", 2, "v0.1.0"),
    ("fix(parser): handle empty input", 3, None),
    ("docs: document the cli flags", 4, None),
    ("feat(api): add pagination", 5, None),
    ("feat!: drop legacy config", 6, None),
    ("perf: cache tag lookups", 7, None),
    ("refactor: extract renderer", 8, None),
    ("test: cover idempotent append", 9, None),
    ("chore(deps): drop unused vendored file", 10, None),
    ("fix: correct off-by-one", 11, "v0.2.0"),
    ("docs: fix a typo", 12, None),
)


def git(repo: Path, *args: str, env_extra: dict[str, str] | None = None) -> str:
    """在 repo 中执行 git 命令，失败时抛出带 stderr 的异常。"""
    env = os.environ.copy()
    env.update(
        {
            "GIT_AUTHOR_NAME": "Test User",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test User",
            "GIT_COMMITTER_EMAIL": "test@example.com",
        }
    )
    if env_extra:
        env.update(env_extra)

    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} 失败: {proc.stderr.strip()}")
    return proc.stdout


def build_repo(root: str | Path, history: tuple[tuple[str, int, str | None], ...] = HISTORY) -> Path:
    """按 history 逐条提交并打 tag，返回仓库路径。"""
    repo = Path(root)
    repo.mkdir(parents=True, exist_ok=True)
    git(repo, "init", "-q", "-b", "main")

    for index, (message, day, tag) in enumerate(history, start=1):
        (repo / f"file{index}.txt").write_text(f"change {index}\n", encoding="utf-8")
        git(repo, "add", ".")
        stamp = f"2026-01-{day:02d}T12:00:00+00:00"
        git(
            repo,
            "commit",
            "-q",
            "-m",
            message,
            env_extra={"GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp},
        )
        if tag:
            git(repo, "tag", tag, env_extra={"GIT_COMMITTER_DATE": stamp})
    return repo
