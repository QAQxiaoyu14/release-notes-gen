# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [v0.2.0] - 2026-02-11

> Changes in `v0.1.0` → `v0.2.0`

### Features

- `b2508e2` feat!: drop Python 3.9 support — **BREAKING CHANGE**
- `6725f6e` feat(api): add pagination

### Bug Fixes

- `0de5143` fix: correct off-by-one in window
- `09923af` fix(parser): handle empty input

### Performance Improvements

- `b741069` perf: cache tag lookups

### Code Refactoring

- `7f4ec75` refactor: extract renderer

### Documentation

- `f236118` docs: document the CLI flags

### Tests

- `4c1e22b` test: cover idempotent append

### Chores

- `47f0c07` chore(deps): remove unused vendored file
