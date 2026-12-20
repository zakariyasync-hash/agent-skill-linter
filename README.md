# agent-skill-linter

One Agent Skill that lints other Agent Skills.

`agent-skill-linter` validates a skill folder (`SKILL.md`) for the
structural problems that make skills fail to load, fail to trigger, or
leak secrets when published: missing or unclosed frontmatter, invalid
names, vague descriptions, dangling file references, and
credential-shaped strings. It ships with a zero-dependency Python
script, so the check is deterministic and runs anywhere Python 3.10+
runs, including in CI.

## Repository layout

```text
skills/
  agent-skill-linter/
    SKILL.md                  # the skill itself (instructions for the agent)
    scripts/
      lint_skill.py           # the linter (Python 3.10+, no dependencies)
    references/
      rules.md                # every rule, with rationale
tests/
  test_lint_skill.py          # unit tests (stdlib unittest)
```

This repository intentionally contains exactly one skill.

## Use it as a skill

Copy the skill folder into your agent's skills directory. For Claude
Code, for example:

```bash
git clone https://github.com/zakariyasync-hash/agent-skill-linter.git
cp -r agent-skill-linter/skills/agent-skill-linter ~/.claude/skills/
```

Then ask your agent to lint a skill, for example:

> Lint the skill in `~/my-skills/pdf-tools` and fix any errors.

The agent reads `SKILL.md`, runs the bundled script, explains the
findings, and re-runs the linter after fixing them.

## Use the linter directly

```bash
python3 skills/agent-skill-linter/scripts/lint_skill.py /path/to/skill-folder
python3 skills/agent-skill-linter/scripts/lint_skill.py --json skill-a skill-b
```

A path may be a skill folder or a `SKILL.md` file. Several paths may
be linted in one run.

Exit codes:

| Code | Meaning |
| ---- | ------- |
| `0` | No errors. Warnings may still be present. |
| `1` | At least one error was found. |
| `2` | Invalid input: empty path, missing path, or not a skill folder / `SKILL.md` file. |

Example output for a broken skill:

```text
FAIL my-skill/SKILL.md (2 errors, 1 warnings)
  ERROR [name-folder-mismatch] name 'pdf-tool' does not match folder name 'my-skill'
  ERROR [referenced-file-missing] referenced file does not exist: scripts/extract.py
  WARN [description-no-trigger] description does not say when to use the skill (add a 'Use when ...' clause so agents trigger it)
```

## What is checked

- `SKILL.md` exists, is not empty, and starts with closed YAML
  frontmatter containing `name` and `description`.
- `name` is kebab-case, at most 64 characters, and matches the folder
  name.
- `description` is 20-1024 characters and says when to use the skill.
- The body is not empty and stays under 500 lines.
- Local files referenced from the body (`scripts/...`,
  `references/...`, `assets/...`, relative Markdown links) exist.
- No credential-shaped strings (API keys, tokens, private keys) are
  present. Findings report the file and line only, never the secret.

Full rule list: [skills/agent-skill-linter/references/rules.md](skills/agent-skill-linter/references/rules.md).

## Scope and limits

- Read-only: the linter never edits the skill it checks, installs
  anything, or makes network requests.
- Structural only: a passing lint does not prove the instructions
  inside a skill are correct. Test the skill's behaviour separately.
- The frontmatter parser covers the simple `key: value` subset skills
  use, including folded (`|`, `>`) multi-line values. Exotic YAML is
  reported as a warning instead of being guessed at.

## Development

```bash
python3 -m unittest discover -s tests -v
python3 skills/agent-skill-linter/scripts/lint_skill.py skills/agent-skill-linter
```

CI (GitHub Actions) runs both commands on Python 3.10 and 3.12 for
every push and pull request.


## License

MIT. See [LICENSE](LICENSE).
