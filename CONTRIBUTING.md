# Contributing

Thanks for helping improve `agent-skill-linter`.

## Ground rules

- This repository contains exactly one skill:
  `skills/agent-skill-linter/`. Proposals that add a second skill
  belong in their own repository.
- The linter stays zero-dependency (Python 3.10+ standard library
  only) and read-only: it must never edit the skill it checks, install
  anything, or make network requests.
- Findings must never echo a detected secret. Report the rule, file,
  and line number only.

## Before opening a pull request

```bash
python3 -m unittest discover -s tests -v
python3 skills/agent-skill-linter/scripts/lint_skill.py skills/agent-skill-linter
```

Both must pass. New rules need a unit test and an entry in
`skills/agent-skill-linter/references/rules.md` explaining why the
rule exists. Rule identifiers are stable: rename one only with a
changelog entry, since CI output and issues refer to them.

## Reporting a false positive

Open an issue with the smallest `SKILL.md` that reproduces it, the
command you ran, and the full output. Redact any real credentials
before posting.
