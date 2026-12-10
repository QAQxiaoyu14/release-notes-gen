# release-notes-gen

> 从 **Conventional Commits** 自动生成 **Release Notes** / **CHANGELOG** 的命令行工具。
> 纯本地 · 仅 Python 3.10+ 标准库 · 零外部 API · 不绑定任何模型 · **没有 API Key 也能跑**。

`release-notes-gen` 读取本机 `git log`，把符合 [Conventional Commits](https://www.conventionalcommits.org/) 的提交按 `feat`、`fix`、`docs`、`perf`、`refactor`、`test`、`chore` 等类型分组，输出带**短 hash**和**提交标题**的 Markdown。

## 定位与边界

本工具与同系列的 `pr-guard`、`issue-triage-bot`、`diffgrok` 职责不重叠：它**不**检查 PR、**不**分诊 Issue、**不**分析代码 diff、**不**调用任何 LLM / 模型服务，只做一件事——把已经落地的提交历史汇总成面向用户的版本变更说明。

| 维度 | 说明 |
| --- | --- |
| 输入 | 本机 git 仓库的提交历史与 tag |
| 输出 | Markdown Release Notes、CHANGELOG.md 版本条目 |
| 依赖 | Python 3.10+ 标准库 + 本机 `git`（运行时零第三方包） |
| 网络 | 不发起任何请求；不需要 Token、Key、账号 |

## 安装

环境要求：**Python 3.10+** 与本机 **git**。

**方式一：不安装，直接运行**（推荐用于 CI / 临时使用）

```bash
git clone https://github.com/QAQxiaoyu14/release-notes-gen.git
cd release-notes-gen
python3 -m release_notes_gen --help
```

**方式二：pip 安装**（会注册 `release-notes-gen` 命令）

```bash
pip install .
# 或直接从 GitHub 安装
pip install "git+https://github.com/QAQxiaoyu14/release-notes-gen.git@v0.1.0"

release-notes-gen --help
```

> 两种方式都不需要安装任何运行时第三方依赖。`python3 -m release_notes_gen` 与
> `release-notes-gen` 完全等价；`-V` / `--tool-version` 可查看工具版本。

## 快速开始

```bash
# 两个区间参数都省略：自动取最近两个 tag，结果输出到 stdout
python3 -m release_notes_gen

# 显式指定 tag 区间，写入文件
python3 -m release_notes_gen --from v0.1.0 --to v0.2.0 --output RELEASE_NOTES.md

# 指定仓库路径，并把该版本追加到 CHANGELOG.md
python3 -m release_notes_gen --repo /path/to/repo --to v0.2.0 --changelog

# 输出与追加同时做
python3 -m release_notes_gen --to v0.2.0 --output RELEASE_NOTES.md --changelog
```

当既没有 `--output` 也没有 `--changelog` 时，Markdown 输出到 **stdout**（方便重定向或管道）；
状态提示信息始终写到 **stderr**。

## 参数说明

| 参数 | 说明 | 默认值 |
| --- | --- | --- |
| `--repo PATH` | git 仓库路径，只用于读取提交历史 | `.`（当前目录） |
| `--from REF` | 区间**起点**（不含），可为 tag / 分支 / commit | 自动推断上一个 tag |
| `--to REF` | 区间**终点**（含），可为 tag / 分支 / commit | 自动取最近 tag |
| `--version VERSION` | 本次发布的版本号标签，用于标题与 CHANGELOG 幂等判断 | `--to` 是 tag 时沿用该 tag 名，否则 `Unreleased` |
| `--title TEXT` | 自定义 Release Notes 标题 | `Release Notes — <version>` |
| `--date YYYY-MM-DD` | 发布日期 | `--to` 对应提交的日期，取不到则用今天 |
| `--format markdown` | 输出格式（当前仅支持 `markdown`） | `markdown` |
| `--output FILE` | 把 Release Notes 写入指定文件 | 未指定则输出到 stdout |
| `--changelog [FILE]` | 把该版本追加到 CHANGELOG 文件（幂等） | 不启用；带参数时默认 `CHANGELOG.md` |
| `-V` / `--tool-version` | 打印工具版本并退出 | — |
| `-h` / `--help` | 查看帮助 | — |

> `--output`、`--changelog` 的相对路径均相对**当前工作目录**解析；`--repo` 只影响去哪里读 git。

### tag 区间推断规则

| `--from` | `--to` | 实际区间 |
| --- | --- | --- |
| 省略 | 省略 | `倒数第二个 tag .. 最近的 tag` |
| `v0.1.0` | 省略 | `v0.1.0 .. 最近的 tag` |
| 省略 | `v0.2.0` | `v0.2.0 之前最近的 tag .. v0.2.0` |
| `v0.1.0` | `v0.2.0` | `v0.1.0 .. v0.2.0` |
| 省略 | `HEAD` | `最近的 tag .. HEAD`（版本号为 `Unreleased`） |

仓库没有任何 tag 时：`--to` 退化为 `HEAD`，`--from` 为 `None`（即从第一个提交开始），版本号为 `Unreleased`。
git 提交中的 merge commit 会被自动排除（`--no-merges`）。

## Conventional Commits 分组

解析格式为 `<type>[(scope)][!]: <description>`，并识别 footer 中的 `BREAKING CHANGE: ...`。
分组章节按下表顺序输出，空章节不显示；不匹配规范或未知 type 的提交统一归入 **Other Changes**，不会丢失。

| type | 章节 |
| --- | --- |
| `feat` | Features |
| `fix` | Bug Fixes |
| `perf` | Performance Improvements |
| `refactor` | Code Refactoring |
| `docs` | Documentation |
| `test` | Tests |
| `build` | Build System |
| `ci` | Continuous Integration |
| `chore` | Chores |
| `style` | Styles |
| `revert` | Reverts |
| 其他 / 非规范提交 | Other Changes |

带 `!` 或 `BREAKING CHANGE:` footer 的提交会在条目后标注 `**BREAKING CHANGE**`。

## 输出示例

下面这份是**真实跑出来的输出**（示例仓库 `v0.1.0..v0.2.0` 区间，未做任何人工修饰）：

```markdown
# Release Notes — v0.2.0

> `v0.1.0` → `v0.2.0` · 9 commits · 2026-02-11

## Features

- `b2508e2` feat!: drop Python 3.9 support — **BREAKING CHANGE**
- `6725f6e` feat(api): add pagination

## Bug Fixes

- `0de5143` fix: correct off-by-one in window
- `09923af` fix(parser): handle empty input

## Performance Improvements

- `b741069` perf: cache tag lookups

## Code Refactoring

- `7f4ec75` refactor: extract renderer

## Documentation

- `f236118` docs: document the CLI flags

## Tests

- `4c1e22b` test: cover idempotent append

## Chores

- `47f0c07` chore(deps): remove unused vendored file

---

_Generated with release-notes-gen · Python standard library only · no API key._
```

完整示例文件见 [`examples/RELEASE_NOTES.md`](examples/RELEASE_NOTES.md) 与 [`examples/CHANGELOG.md`](examples/CHANGELOG.md)。

## CHANGELOG.md 幂等追加

`--changelog` 的行为：

1. 文件不存在 → 创建，写入 Keep a Changelog 风格的头部，再写入该版本段落。
2. 文件已存在 → 把新版本段落插入到**版本列表最顶部**（首个 `## ` 标题之前），保持时间倒序。
3. **幂等**：若文件中已存在该版本号标题（兼容 `## v0.2.0`、`## [v0.2.0] - 2026-12-10` 等写法），则**不写入**、文件内容不变，仅在 stderr 提示跳过。

因此下面连跑两次，CHANGELOG.md 里只会出现一份 `v0.2.0`：

```bash
python3 -m release_notes_gen --to v0.2.0 --changelog
python3 -m release_notes_gen --to v0.2.0 --changelog   # ↷ 已包含版本 v0.2.0，跳过
```

CHANGELOG 中的版本段落使用 `## [v0.2.0] - <date>` 作为标题，分组用 `###`（比独立 Release Notes 降一级），条目同样带短 hash 与提交标题。

## GitHub Action

本仓库根目录的 [`action.yml`](action.yml) 是一个 **composite action**，通过 `PYTHONPATH` 直接运行包，无需 pip 安装。

在**其他仓库**中使用：

```yaml
- uses: actions/checkout@v4
  with:
    fetch-depth: 0        # 关键：必须拉取完整历史与所有 tag
- uses: QAQxiaoyu14/release-notes-gen@v0.1.0
  with:
    to: v0.2.0
    output: RELEASE_NOTES.md
    changelog: "true"
```

在**本仓库**中使用可直接 `uses: ./`。完整示例见 [`.github/workflows/release-notes.yml`](.github/workflows/release-notes.yml)。

### Action inputs

| input | 说明 | 默认值 |
| --- | --- | --- |
| `repo` | git 仓库路径 | `.` |
| `from` | 起点 ref/tag（不含） | 空（自动推断） |
| `to` | 终点 ref/tag（含） | 空（最近 tag） |
| `version` | 版本号标签 | 空（自动推导） |
| `title` | 自定义标题 | 空 |
| `date` | 发布日期 `YYYY-MM-DD` | 空 |
| `format` | 输出格式 | `markdown` |
| `output` | Release Notes 输出文件；设为空字符串可跳过 | `RELEASE_NOTES.md` |
| `changelog` | 设为 `true` 时追加到 CHANGELOG（幂等） | `false` |
| `changelog_path` | CHANGELOG 文件路径 | `CHANGELOG.md` |

> ⚠️ `actions/checkout` 默认只拉取浅历史（单提交），**必须**设置 `fetch-depth: 0`，否则 tag 与历史提交不可见，区间解析会失败或结果不完整。

## 项目结构

```
release-notes-gen/
├── release_notes_gen/
│   ├── __init__.py       # 版本号
│   ├── __main__.py       # python -m release_notes_gen 入口
│   ├── cli.py            # argparse 参数与流程编排
│   ├── commits.py       # Conventional Commits 解析与分组
│   ├── gitlog.py        # git 命令封装、tag 区间推断、提交读取
│   ├── render.py        # Markdown 渲染
│   └── changelog.py      # CHANGELOG 幂等写入
├── tests/                # unittest 单元测试
├── examples/             # 真实生成的示例产物
├── .github/workflows/    # 示例 workflow
├── action.yml            # GitHub Action 定义
├── pyproject.toml
├── README.md
├── LICENSE
└── .gitignore
```

## 开发与测试

只使用标准库 `unittest`，无需安装测试框架：

```bash
python3 -m unittest discover -s tests -v
```

手工冒烟（在任意带 tag 的 git 仓库中）：

```bash
python3 -m release_notes_gen --output RELEASE_NOTES.md
python3 -m release_notes_gen --to <tag> --changelog
python3 -m release_notes_gen --to <tag> --changelog   # 第二次应提示跳过
```

## 许可证

[MIT](LICENSE)
