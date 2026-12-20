import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


KIT = Path(__file__).resolve().parents[1]
CLI = KIT / "bin/workspace.py"
STATE = Path("bin/workspace-standard/state.json")


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.parent = Path(self.temporary.name).resolve()

    def cli(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return json.loads(result.stdout if status != 2 else result.stderr)

    def git(self, path, *args):
        return subprocess.run(
            ["git", "-C", str(path), *args], check=True, capture_output=True, text=True
        ).stdout.strip()

    def repo(self, path):
        path.mkdir(parents=True)
        self.git(path, "init", "-q", "-b", "main")
        self.git(path, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "--allow-empty", "-qm", "Initial")
        return path

    def test_dry_run_and_idempotent_single_repository(self):
        root = self.repo(self.parent / "single")
        before = self.git(root, "status", "--porcelain")
        plan = self.cli("init", root, "--profile", "single-repository", "--name", "Example", "--purpose", "Fixture")
        self.assertTrue(plan["create"])
        self.assertFalse((root / STATE).exists())
        self.assertEqual(self.git(root, "status", "--porcelain"), before)
        result = self.cli("init", root, "--profile", "single-repository", "--name", "Example", "--purpose", "Fixture", "--apply")
        self.assertEqual(result["status"], "in_progress")
        state = json.loads((root / STATE).read_text())
        self.assertIsNone(state["adopted_version"])
        self.assertEqual(state["target_version"], (KIT / "VERSION").read_text().strip())
        self.assertEqual((root / "AGENTS.md").read_text().splitlines()[0], "# Example")
        self.assertIn("@AGENTS.md", (root / "CLAUDE.md").read_text())
        self.assertEqual(
            (root / ".agents/skills/task/SKILL.md").read_bytes(),
            (root / ".claude/skills/task/SKILL.md").read_bytes(),
        )
        for private in ["bin/memory/MEMORY.md", STATE.as_posix(), "docs/tasks/_template/state.md",
                        "docs/reference/workspace.md"]:
            self.assertEqual(self.git(root, "check-ignore", "--", private), private)
        state_before = (root / STATE).read_bytes()
        exclude_before = (root / ".git/info/exclude").read_bytes()
        self.assertFalse(self.cli("check", root)["drift"])
        self.assertIn("already initialized", self.cli("init", root, "--apply")["action"])
        self.assertEqual((root / STATE).read_bytes(), state_before)
        self.assertEqual((root / ".git/info/exclude").read_bytes(), exclude_before)

    def test_unregistered_conflict_never_overwrites(self):
        root = self.parent / "existing"
        root.mkdir()
        original = b"# Original rules\n"
        (root / "AGENTS.md").write_bytes(original)
        result = self.cli("init", root, "--apply", status=1)
        self.assertIn("AGENTS.md", result["conflicts"])
        self.assertEqual((root / "AGENTS.md").read_bytes(), original)
        self.assertFalse((root / STATE).exists())
        self.assertFalse((root / "CLAUDE.md").exists())

    def test_drift_and_baseline(self):
        root = self.parent / "new"
        self.cli("init", root, "--apply")
        agent = root / "AGENTS.md"
        agent.write_text(agent.read_text() + "\nLocal preference\n")
        state = json.loads((root / STATE).read_text())
        baseline = next(item for item in state["managed_files"] if item["path"] == "AGENTS.md")
        (root / baseline["baseline_path"]).write_text("invalid baseline")
        drift = self.cli("check", root, status=1)["drift"]
        self.assertTrue(any(item["status"] == "locally modified" for item in drift))
        self.assertTrue(any(item["status"] == "baseline missing or modified" for item in drift))
        self.cli("init", root, "--apply", status=1)
        self.assertIn("Local preference", agent.read_text())

    def test_multi_repository_and_linked_worktree(self):
        root = self.parent / "multi"
        root.mkdir()
        first = self.repo(root / "backend")
        second = self.repo(root / "frontend")
        self.git(first, "worktree", "add", "-qb", "fixture", str(root / "backend-wt"))
        before = [self.git(path, "status", "--porcelain") for path in (first, second)]
        info = self.cli("inspect", root)
        self.assertEqual(info["profile"], "multi-repository")
        self.assertEqual({item["kind"] for item in info["repositories"]}, {"original", "worktree"})
        self.cli("init", root, "--apply")
        self.assertFalse(self.cli("check", root)["drift"])
        self.assertEqual([self.git(path, "status", "--porcelain") for path in (first, second)], before)

    def test_symlink_and_nested_repo_rejected_before_mutation(self):
        root = self.parent / "unsafe"
        root.mkdir()
        outside = self.parent / "outside"
        outside.mkdir()
        try:
            (root / "bin").symlink_to(outside, target_is_directory=True)
        except OSError:
            pass
        else:
            self.cli("init", root, "--apply", status=2)
            self.assertFalse(list(outside.iterdir()))
            self.assertFalse((root / "AGENTS.md").exists())
        repo = self.repo(self.parent / "repo")
        self.cli("init", repo / "nested" / "deep", "--apply", status=2)
        self.assertFalse((repo / "nested").exists())

    def test_company_scope_and_independent_projects(self):
        company = self.parent / "company"
        company.mkdir()
        first = company / "application"
        first.mkdir()
        first_repo = self.repo(first / "backend")
        second = company / "platform"
        second.mkdir()
        self.repo(second / "backend")
        self.repo(second / "frontend")
        first_before = self.git(first_repo, "status", "--porcelain")
        info = self.cli("inspect", company, "--scope", "company")
        self.assertEqual(info["repositories"], [])
        self.assertEqual({item["path"] for item in info["projects"]}, {"application", "platform"})
        self.cli("init", company, "--profile", "company", "--apply")
        state = json.loads((company / STATE).read_text())
        self.assertEqual(state["scope"], "company")
        self.assertFalse((company / ".git").exists())
        self.assertFalse((first / STATE).exists())
        self.assertEqual(self.git(first_repo, "status", "--porcelain"), first_before)
        company_before = (company / STATE).read_bytes()
        self.cli("init", first, "--apply")
        self.cli("init", second, "--apply")
        for project, expected_profile in [(first, "multi-repository"), (second, "multi-repository")]:
            state = json.loads((project / STATE).read_text())
            self.assertEqual(state["scope"], "project")
            self.assertEqual(state["profile"], expected_profile)
            self.assertEqual(state["company"]["relative_root"], "..")
            self.assertIn("../docs/runbooks/company-policy.md", (project / "AGENTS.md").read_text())
            self.assertFalse(self.cli("check", project)["drift"])
        self.assertEqual((company / STATE).read_bytes(), company_before)
        self.assertFalse(self.cli("check", company)["drift"])
        self.assertFalse((second / "backend" / STATE).exists())
        self.cli("init", second / "backend", "--apply", status=2)
        self.cli("init", company, "--profile", "single-repository", "--apply", status=2)
        policy = company / "docs/runbooks/company-policy.md"
        policy.write_text(policy.read_text() + "\nCompany policy update\n")
        drift = self.cli("check", first, status=1)["drift"]
        self.assertIn({"path": "company", "status": "company contract changed; reconcile"}, drift)

    def test_company_association_existing_project_and_relocation(self):
        company = self.parent / "organization"
        child = company / "project"
        self.cli("init", child, "--apply")
        self.cli("init", company, "--profile", "company", "--apply")
        drift = self.cli("check", child, status=1)["drift"]
        self.assertIn({"path": "company", "status": "company association not adopted"}, drift)
        other = company / "new-project"
        self.cli("init", other, "--apply")
        moved = self.parent / "renamed-company"
        company.rename(moved)
        self.assertFalse(self.cli("check", moved / "new-project")["drift"])

    def test_retry_after_partial_scaffold(self):
        root = self.parent / "partial"
        self.cli("init", root, "--apply")
        (root / STATE).unlink()
        self.cli("init", root, "--apply")
        self.assertFalse(self.cli("check", root)["drift"])


if __name__ == "__main__":
    unittest.main()
