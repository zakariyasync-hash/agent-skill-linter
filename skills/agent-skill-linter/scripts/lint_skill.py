#!/usr/bin/env python3
"""Lint an Agent Skill folder (SKILL.md) with zero dependencies.

Usage:
    python3 lint_skill.py [--json] PATH [PATH ...]

PATH is a skill folder (the directory containing SKILL.md) or a
SKILL.md file itself.

Exit codes:
    0  no errors (warnings may be present)
    1  at least one error
    2  invalid input (empty, missing, or not a skill path)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FRONTMATTER_FIELD_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$")
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
BACKTICK_PATH_RE = re.compile(r"`((?:scripts|references|assets)/[^`\s]+)`")
SECRET_PATTERNS = [
    ("OpenAI-style API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("bearer token", re.compile(r"\bBearer\s+[A-Za-z0-9._-]{20,}\b")),
]

MAX_NAME_LENGTH = 64
MIN_DESCRIPTION_LENGTH = 20
MAX_DESCRIPTION_LENGTH = 1024
MAX_BODY_LINES = 500


class Finding:
    def __init__(self, level: str, rule: str, message: str, line: int | None = None):
        self.level = level
        self.rule = rule
        self.message = message
        self.line = line

    def to_dict(self) -> dict:
        data = {"level": self.level, "rule": self.rule, "message": self.message}
        if self.line is not None:
            data["line"] = self.line
        return data

    def __str__(self) -> str:
        where = f" (line {self.line})" if self.line is not None else ""
        return f"{self.level} [{self.rule}] {self.message}{where}"


def resolve_skill_file(raw_path: str) -> Path:
    """Return the SKILL.md path for a user-supplied path or raise ValueError."""
    if raw_path is None or not str(raw_path).strip():
        raise ValueError("empty path: give a skill folder or a SKILL.md file")
    path = Path(str(raw_path).strip()).expanduser()
    if not path.exists():
        raise ValueError(f"path does not exist: {path}")
    if path.is_dir():
        skill_file = path / "SKILL.md"
        if not skill_file.is_file():
            raise ValueError(f"no SKILL.md inside folder: {path}")
        return skill_file
    if path.is_file():
        if path.name != "SKILL.md":
            raise ValueError(f"file is not named SKILL.md: {path}")
        return path
    raise ValueError(f"not a file or folder: {path}")


def parse_frontmatter(lines: list[str]) -> tuple[dict[str, str], int, list[Finding]]:
    """Parse the simple `key: value` frontmatter subset skills use.

    Returns (fields, body_start_index, findings). Multi-line values
    introduced with `|` or `>` are folded into one string.
    """
    findings: list[Finding] = []
    if not lines or lines[0].strip() != "---":
        findings.append(Finding("ERROR", "frontmatter-missing",
                                "SKILL.md must start with a '---' frontmatter block"))
        return {}, 0, findings

    fields: dict[str, str] = {}
    current_key: str | None = None
    folded: list[str] = []

    def flush() -> None:
        nonlocal current_key, folded
        if current_key is not None and folded:
            fields[current_key] = " ".join(part.strip() for part in folded).strip()
        current_key = None
        folded = []

    for index in range(1, len(lines)):
        line = lines[index]
        if line.strip() == "---":
            flush()
            return fields, index + 1, findings
        match = FRONTMATTER_FIELD_RE.match(line)
        if match and not line.startswith((" ", "\t")):
            flush()
            key, value = match.group(1), match.group(2).strip()
            if value in ("|", ">", "|-", ">-", "|+", ">+"):
                current_key = key
                folded = []
            else:
                fields[key] = value.strip("\"'")
        elif current_key is not None:
            folded.append(line)
        elif line.strip():
            findings.append(Finding("WARN", "frontmatter-line",
                                    f"unparsed frontmatter line: {line.strip()!r}",
                                    line=index + 1))

    findings.append(Finding("ERROR", "frontmatter-unclosed",
                            "frontmatter block is never closed with '---'"))
    return fields, len(lines), findings


def check_name(fields: dict[str, str], folder_name: str) -> list[Finding]:
    findings: list[Finding] = []
    name = fields.get("name", "").strip()
    if not name:
        findings.append(Finding("ERROR", "name-missing",
                                "frontmatter has no 'name' field"))
        return findings
    if len(name) > MAX_NAME_LENGTH:
        findings.append(Finding("ERROR", "name-too-long",
                                f"name is {len(name)} characters, maximum is {MAX_NAME_LENGTH}"))
    if not KEBAB_RE.match(name):
        findings.append(Finding("ERROR", "name-not-kebab-case",
                                f"name {name!r} must be lowercase kebab-case "
                                "(letters, digits, single hyphens)"))
    if name != folder_name:
        findings.append(Finding("ERROR", "name-folder-mismatch",
                                f"name {name!r} does not match folder name {folder_name!r}"))
    return findings


def check_description(fields: dict[str, str]) -> list[Finding]:
    findings: list[Finding] = []
    description = fields.get("description", "").strip()
    if not description:
        findings.append(Finding("ERROR", "description-missing",
                                "frontmatter has no 'description' field"))
        return findings
    if len(description) < MIN_DESCRIPTION_LENGTH:
        findings.append(Finding("ERROR", "description-too-short",
                                f"description is {len(description)} characters, "
                                f"minimum is {MIN_DESCRIPTION_LENGTH}"))
    if len(description) > MAX_DESCRIPTION_LENGTH:
        findings.append(Finding("ERROR", "description-too-long",
                                f"description is {len(description)} characters, "
                                f"maximum is {MAX_DESCRIPTION_LENGTH}"))
    lowered = description.lower()
    if "use when" not in lowered and "use this" not in lowered and "whenever" not in lowered:
        findings.append(Finding("WARN", "description-no-trigger",
                                "description does not say when to use the skill "
                                "(add a 'Use when ...' clause so agents trigger it)"))
    return findings


def check_body(lines: list[str], body_start: int, skill_dir: Path) -> list[Finding]:
    findings: list[Finding] = []
    body_lines = lines[body_start:]
    if not any(line.strip() for line in body_lines):
        findings.append(Finding("ERROR", "body-empty",
                                "SKILL.md has no instructions after the frontmatter"))
        return findings
    if len(body_lines) > MAX_BODY_LINES:
        findings.append(Finding("WARN", "body-too-long",
                                f"body is {len(body_lines)} lines; move detail into "
                                f"references/ to stay under {MAX_BODY_LINES} lines"))

    referenced: set[str] = set()
    for offset, line in enumerate(body_lines):
        line_number = body_start + offset + 1
        for target in MARKDOWN_LINK_RE.findall(line):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            if "..." in target:
                continue
            referenced.add(target.split("#", 1)[0])
        for target in BACKTICK_PATH_RE.findall(line):
            if "..." in target:  # placeholder in prose, not a real path
                continue
            referenced.add(target.rstrip(".,;:"))
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                findings.append(Finding("ERROR", "secret-detected",
                                        f"possible {label} in SKILL.md; remove it and "
                                        "rotate the credential", line=line_number))

    for target in sorted(referenced):
        if not target:
            continue
        if not (skill_dir / target).exists():
            findings.append(Finding("ERROR", "referenced-file-missing",
                                    f"referenced file does not exist: {target}"))
    return findings


def lint_skill(raw_path: str) -> dict:
    """Lint one skill path. Raises ValueError for invalid input."""
    skill_file = resolve_skill_file(raw_path)
    text = skill_file.read_text(encoding="utf-8", errors="replace")
    findings: list[Finding] = []
    if not text.strip():
        findings.append(Finding("ERROR", "file-empty", "SKILL.md is empty"))
        lines: list[str] = []
        fields, body_start = {}, 0
    else:
        lines = text.splitlines()
        fields, body_start, frontmatter_findings = parse_frontmatter(lines)
        findings.extend(frontmatter_findings)
        if fields:
            findings.extend(check_name(fields, skill_file.parent.name))
            findings.extend(check_description(fields))
        findings.extend(check_body(lines, body_start, skill_file.parent))

    errors = sum(1 for f in findings if f.level == "ERROR")
    warnings = sum(1 for f in findings if f.level == "WARN")
    return {
        "path": str(skill_file),
        "name": fields.get("name") if 'fields' in locals() else None,
        "errors": errors,
        "warnings": warnings,
        "ok": errors == 0,
        "findings": [f.to_dict() for f in findings],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Lint an Agent Skill folder (SKILL.md).")
    parser.add_argument("paths", nargs="+",
                        help="skill folder(s) or SKILL.md file(s) to lint")
    parser.add_argument("--json", action="store_true",
                        help="print results as JSON")
    args = parser.parse_args(argv)

    results = []
    for raw_path in args.paths:
        try:
            results.append(lint_skill(raw_path))
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for result in results:
            status = "OK" if result["ok"] else "FAIL"
            print(f"{status} {result['path']} "
                  f"({result['errors']} errors, {result['warnings']} warnings)")
            for finding in result["findings"]:
                where = f" (line {finding['line']})" if "line" in finding else ""
                print(f"  {finding['level']} [{finding['rule']}] "
                      f"{finding['message']}{where}")

    return 0 if all(result["ok"] for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
