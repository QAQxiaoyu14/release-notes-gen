"""git 命令封装：tag 列表、区间推断、提交读取。

只依赖本机 ``git`` 可执行文件与 Python 标准库，不访问任何远程仓库或 API。
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass

from .commits import Commit, parse_commit

# 用 ASCII 控制字符作分隔符，避免提交信息里的冒号/换行干扰解析。
_UNIT_SEP = "\x1f"
_RECORD_SEP = "\x1e"
_LOG_FORMAT = f"%H{_UNIT_SEP}%h{_UNIT_SEP}%s{_UNIT_SEP}%b{_RECORD_SEP}"


class GitError(RuntimeError):
    """git 调用失败（未安装、非仓库、ref 不存在等）。"""


def run_git(repo: str, args: list[str]) -> str:
    """在 ``repo`` 目录执行 git 命令并返回 stdout 文本。"""
    command = ["git", "-C", str(repo), *args]
    try:
        proc = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError as exc:
        raise GitError("找不到 git 可执行文件，请确认已安装 git 且在 PATH 中") from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise GitError(f"git 命令执行失败: {' '.join(command)}\n{detail}")
    return proc.stdout


def list_tags(repo: str) -> list[str]:
    """返回 tag 列表，按创建时间从新到旧排序（最新在前）。"""
    output = run_git(
        repo,
        [
            "for-each-ref",
            "--sort=-creatordate",
            "--format=%(refname:short)",
            "refs/tags",
        ],
    )
    return [line.strip() for line in output.splitlines() if line.strip()]


@dataclass(frozen=True, slots=True)
class CommitRange:
    """一次生成任务所覆盖的提交区间。"""

    from_ref: str | None  # 起点（不含）；None 表示从仓库第一个提交开始
    to_ref: str  # 终点（含）
    version: str  # 本次发布的版本号标签
    tags: tuple[str, ...]  # 仓库中按时间倒序的 tag 快照

    @property
    def revision(self) -> str:
        """可直接传给 ``git log`` 的 revision 表达式。"""
        return f"{self.from_ref}..{self.to_ref}" if self.from_ref else self.to_ref


def resolve_range(
    repo: str,
    from_ref: str | None = None,
    to_ref: str | None = None,
    version: str | None = None,
) -> CommitRange:
    """推断提交区间与版本号。

    规则（"省略时自动取最近两个 tag"）：

    * ``--to`` 省略：取最新 tag；仓库没有任何 tag 时取 ``HEAD``。
    * ``--from`` 省略：取 ``to`` 之前最近的一个 tag；找不到则为 ``None``
      （表示从仓库第一个提交开始）。
    * ``--version`` 省略：``to`` 是某个 tag 时沿用该 tag 名，否则为
      ``Unreleased``。
    """
    tags = list_tags(repo)
    tag_tuple = tuple(tags)

    to = to_ref or (tags[0] if tags else "HEAD")

    if from_ref:
        frm: str | None = from_ref
    else:
        frm = None
        for index, tag in enumerate(tags):
            if tag == to:
                if index + 1 < len(tags):
                    frm = tags[index + 1]
                break
        else:
            # to 不是仓库里的 tag（例如 HEAD / 分支名）：以最新 tag 作为起点。
            if tags and tags[0] != to:
                frm = tags[0]
        if frm == to:
            frm = None

    ver = version or (to if to in tag_tuple else "Unreleased")
    return CommitRange(from_ref=frm, to_ref=to, version=ver, tags=tag_tuple)


def parse_log(raw: str) -> list[Commit]:
    """把 ``git log --format`` 的输出解析成 :class:`Commit` 列表。"""
    commits: list[Commit] = []
    for record in raw.split(_RECORD_SEP):
        record = record.strip("\r\n")
        if not record.strip():
            continue
        parts = record.split(_UNIT_SEP)
        if len(parts) < 4:
            continue
        sha = parts[0].strip()
        short_sha = parts[1].strip()
        subject = parts[2].strip()
        body = _UNIT_SEP.join(parts[3:]).strip()
        commits.append(parse_commit(sha, short_sha, subject, body))
    return commits


def read_commits(repo: str, commit_range: CommitRange) -> list[Commit]:
    """读取区间内的提交（排除 merge commit，保持 git log 的新→旧顺序）。"""
    output = run_git(
        repo,
        ["log", "--no-merges", f"--format={_LOG_FORMAT}", commit_range.revision],
    )
    return parse_log(output)


def ref_date(repo: str, ref: str) -> str:
    """返回 ref 对应提交的 committer 日期（YYYY-MM-DD），失败返回空串。"""
    try:
        return run_git(repo, ["log", "-1", "--format=%cs", ref]).strip()
    except GitError:
        return ""
