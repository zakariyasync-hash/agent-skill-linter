# Changelog

## 0.1.0 - 2026-12-20

- Initial release: the `agent-skill-linter` skill with a
  zero-dependency Python linter for Agent Skill folders.
- Checks frontmatter, naming, description quality, body length,
  referenced files, and credential-shaped strings.
- Human and `--json` output; exit codes 0 (ok), 1 (errors found),
  2 (invalid input).
- Unit tests covering valid skills, structural errors, secret
  detection, and invalid input.
- CI with GitHub Actions on Python 3.10 and 3.12.
