---
name: agent-skill-linter
description: Lint and validate an Agent Skill folder (SKILL.md frontmatter, naming, description quality, referenced files, and leaked secrets) with a bundled zero-dependency Python script. Use when creating, reviewing, publishing, or debugging a skill for Claude Code or another AI agent, when a skill fails to trigger or load, or when checking a skills repository before release.
---

# Agent Skill Linter

Validate one skill folder at a time and report problems as concrete,
fixable findings instead of guesses. The bundled script is deterministic:
the same folder always produces the same result, so it is safe to run in
CI and before publishing a skills repository.

## When to use

- A new skill was just written and needs a structural check.
- A skill does not trigger, does not load, or behaves inconsistently.
- A repository of skills is about to be published or released.
- A pull request adds or edits a `SKILL.md`.

## Workflow

1. Locate the skill folder: the directory that directly contains
   `SKILL.md`. If the user gave a path to `SKILL.md` itself, that also
   works.
2. Run the linter from this skill's directory:

   ```bash
   python3 scripts/lint_skill.py /path/to/skill-folder
   ```

   Add `--json` when another tool or script will consume the result.
   Several paths may be given in one run.
3. Read the findings. `ERROR` means the skill is structurally invalid
   or unsafe to publish; `WARN` means it will probably load but is
   likely to trigger poorly or confuse maintainers.
4. Fix errors first, then warnings that affect triggering (a vague
   description is the most common cause of a skill never being used).
   Show the user the exact lines you change.
5. Re-run the linter after fixing. The task is done only when the exit
   code is `0` and remaining warnings are explained to the user.

## Exit codes

| Code | Meaning |
| ---- | ------- |
| `0` | No errors. Warnings may still be present. |
| `1` | At least one error was found. |
| `2` | Invalid input: empty path, missing path, or not a skill folder / `SKILL.md` file. |

## What is checked

- `SKILL.md` exists and is not empty.
- YAML frontmatter is present and closed, with `name` and
  `description` fields.
- `name` is kebab-case, at most 64 characters, and matches the folder
  name.
- `description` is 20-1024 characters and says when to use the skill
  (for example, it contains "use when").
- The body after the frontmatter is not empty and stays under 500
  lines, so detail can move to `references/` instead.
- Local files referenced from the body (`scripts/...`,
  `references/...`, `assets/...`, and relative Markdown links) exist.
- No credential-shaped strings (API keys, tokens, private keys) are
  present anywhere in `SKILL.md`.

The full rule list with rationale lives in
[references/rules.md](references/rules.md).

## Boundaries

- This skill only reads files. It never edits the skill it lints,
  installs anything, or makes network requests.
- A passing lint does not prove the instructions inside the skill are
  correct, only that the package is structurally sound and safe to
  share. Test the skill's actual behaviour separately.
- Never paste a secret the linter found into chat, an issue, or a
  commit message. Report only the file and line number, then rotate
  the credential.
