"""Unit tests for skills/agent-skill-linter/scripts/lint_skill.py.

Run from the repository root:
    python3 -m unittest discover -s tests -v
"""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "skills" / "agent-skill-linter" / "scripts" / "lint_skill.py"

spec = importlib.util.spec_from_file_location("lint_skill", SCRIPT)
lint_skill = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lint_skill)

VALID_SKILL = """---
name: {name}
description: Do a useful thing for the user. Use when the user asks for that thing.
---

# {name}

Follow these steps carefully.
"""


class LintSkillTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def make_skill(self, name="demo-skill", content=None):
        folder = self.root / name
        folder.mkdir(parents=True, exist_ok=True)
        text = content if content is not None else VALID_SKILL.format(name=name)
        (folder / "SKILL.md").write_text(text, encoding="utf-8")
        return folder

    def rules(self, result):
        return {finding["rule"] for finding in result["findings"]}

    def test_valid_skill_passes(self):
        result = lint_skill.lint_skill(str(self.make_skill()))
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["errors"], 0)

    def test_skill_file_path_also_works(self):
        folder = self.make_skill()
        result = lint_skill.lint_skill(str(folder / "SKILL.md"))
        self.assertTrue(result["ok"], result)

    def test_missing_frontmatter_is_error(self):
        folder = self.make_skill(content="# No frontmatter\n\nBody.\n")
        result = lint_skill.lint_skill(str(folder))
        self.assertFalse(result["ok"])
        self.assertIn("frontmatter-missing", self.rules(result))

    def test_name_must_match_folder(self):
        folder = self.make_skill(name="folder-name",
                                 content=VALID_SKILL.format(name="other-name"))
        result = lint_skill.lint_skill(str(folder))
        self.assertIn("name-folder-mismatch", self.rules(result))

    def test_name_must_be_kebab_case(self):
        folder = self.make_skill(name="Bad_Name",
                                 content=VALID_SKILL.format(name="Bad_Name"))
        result = lint_skill.lint_skill(str(folder))
        self.assertIn("name-not-kebab-case", self.rules(result))

    def test_description_without_trigger_warns_but_passes(self):
        content = ("---\nname: demo-skill\n"
                   "description: A sufficiently long description of a capability.\n"
                   "---\n\n# Demo\n\nBody.\n")
        result = lint_skill.lint_skill(str(self.make_skill(content=content)))
        self.assertTrue(result["ok"], result)
        self.assertIn("description-no-trigger", self.rules(result))

    def test_missing_referenced_file_is_error(self):
        content = VALID_SKILL.format(name="demo-skill") + \
            "\nRun `scripts/missing.py` first.\n"
        result = lint_skill.lint_skill(str(self.make_skill(content=content)))
        self.assertIn("referenced-file-missing", self.rules(result))

    def test_existing_referenced_file_passes(self):
        folder = self.make_skill(
            content=VALID_SKILL.format(name="demo-skill") +
            "\nRun `scripts/run.py` first.\n")
        (folder / "scripts").mkdir()
        (folder / "scripts" / "run.py").write_text("print('hi')\n")
        result = lint_skill.lint_skill(str(folder))
        self.assertTrue(result["ok"], result)

    def test_placeholder_paths_are_ignored(self):
        content = VALID_SKILL.format(name="demo-skill") + \
            "\nFiles may live in `scripts/...` or `assets/...`.\n"
        result = lint_skill.lint_skill(str(self.make_skill(content=content)))
        self.assertTrue(result["ok"], result)

    def test_secret_is_error_without_echoing_it(self):
        fake_key = "sk-" + "a" * 32
        content = VALID_SKILL.format(name="demo-skill") + f"\nKey: {fake_key}\n"
        result = lint_skill.lint_skill(str(self.make_skill(content=content)))
        self.assertIn("secret-detected", self.rules(result))
        self.assertNotIn(fake_key, json.dumps(result))

    def test_empty_file_is_error(self):
        folder = self.make_skill(content="")
        result = lint_skill.lint_skill(str(folder))
        self.assertIn("file-empty", self.rules(result))

    def test_invalid_inputs_raise_value_error(self):
        for bad in ("", "   ", str(self.root / "does-not-exist")):
            with self.assertRaises(ValueError):
                lint_skill.lint_skill(bad)
        empty_folder = self.root / "empty-folder"
        empty_folder.mkdir()
        with self.assertRaises(ValueError):
            lint_skill.lint_skill(str(empty_folder))
        wrong_file = self.root / "README.md"
        wrong_file.write_text("hi\n")
        with self.assertRaises(ValueError):
            lint_skill.lint_skill(str(wrong_file))

    def test_cli_exit_codes_and_json(self):
        folder = self.make_skill()
        ok = subprocess.run([sys.executable, str(SCRIPT), "--json", str(folder)],
                            capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        payload = json.loads(ok.stdout)
        self.assertEqual(payload[0]["name"], "demo-skill")
        self.assertTrue(payload[0]["ok"])

        bad = subprocess.run([sys.executable, str(SCRIPT), ""],
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("empty path", bad.stderr)

    def test_this_repositorys_own_skill_passes(self):
        own = REPO_ROOT / "skills" / "agent-skill-linter"
        result = lint_skill.lint_skill(str(own))
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["warnings"], 0, result)


if __name__ == "__main__":
    unittest.main()
