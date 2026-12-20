# Lint rules

Each rule has a stable identifier so CI output and issues can refer to
it precisely. `ERROR` fails the lint (exit code 1); `WARN` is reported
but does not fail it.

## Errors

| Rule | Why it matters |
| ---- | -------------- |
| `file-empty` | An empty `SKILL.md` gives the agent nothing to follow. |
| `frontmatter-missing` | Agents discover skills from frontmatter; without it the skill is invisible. |
| `frontmatter-unclosed` | An unclosed block makes the whole file parse as metadata. |
| `name-missing` | The name is the skill's identity in skill lists. |
| `name-too-long` | Names over 64 characters are rejected by common loaders. |
| `name-not-kebab-case` | Loaders and filesystems disagree on case and spaces; kebab-case is the safe common denominator. |
| `name-folder-mismatch` | The folder name and the declared name must agree, or installs and references break. |
| `description-missing` | The description is the trigger text; without it the skill never fires. |
| `description-too-short` | Under 20 characters cannot describe both capability and trigger. |
| `description-too-long` | Over 1024 characters crowds out every other skill's metadata. |
| `body-empty` | Frontmatter alone contains no instructions. |
| `referenced-file-missing` | A link to a script or reference that does not exist fails mid-task, when it is most expensive. |
| `secret-detected` | Skills get copied and published; a credential inside one leaks everywhere it travels. Remove it and rotate it. |

## Warnings

| Rule | Why it matters |
| ---- | -------------- |
| `frontmatter-line` | A line the simple parser could not read may be silently ignored by loaders too. |
| `description-no-trigger` | Descriptions that only say what a skill does, not when to use it, under-trigger in practice. Add a "Use when ..." clause. |
| `body-too-long` | Bodies over 500 lines load into context on every trigger. Move detail into `references/` and link to it. |

## Invalid input (exit code 2)

Empty paths, paths that do not exist, folders without `SKILL.md`, and
files not named `SKILL.md` are usage errors, not lint findings. The
linter prints one clear line explaining what was wrong and stops, so
scripts can tell "you called me wrong" apart from "the skill is bad".
