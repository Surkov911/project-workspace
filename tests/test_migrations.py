import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import shutil
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "bin"))
import migration_engine as journal

CLI = KIT / "bin/workspace.py"
STATE = Path("bin/workspace-standard/state.json")


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.parent = Path(self.temporary.name).resolve()

    def cli(self, *args, status=0, cli=CLI):
        result = subprocess.run([sys.executable, str(cli), *map(str, args)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return json.loads(result.stdout if status != 2 else result.stderr)

    def release(self, version):
        directory = self.parent / ("kit-" + version)
        directory.mkdir()
        snapshot = KIT / "releases" / version
        if snapshot.is_dir():
            shutil.copytree(snapshot, directory, dirs_exist_ok=True)
        else:
            archive = subprocess.check_output(["git", "-C", str(KIT), "archive", f"v{version}"])
            with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
                bundle.extractall(directory)
        return directory / "bin/workspace.py"

    def test_adopt_preserves_local_files_and_dry_run(self):
        root = self.parent / "legacy"
        root.mkdir()
        (root / "AGENTS.md").write_text("# Existing custom instructions\n")
        (root / "docs").mkdir()
        (root / "docs/README.md").write_text("# Existing knowledge\n")
        before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
        plan = self.cli("adopt", root)
        self.assertEqual({item["path"] for item in plan["project_owned_files"]}, {"AGENTS.md", "docs/README.md"})
        self.assertFalse((root / STATE).exists())
        self.assertEqual({p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}, before)
        result = self.cli("adopt", root, "--apply")
        state = json.loads((root / STATE).read_text())
        self.assertEqual(state["status"], "in_progress")
        self.assertIsNone(state["adopted_version"])
        self.assertEqual(state["profile"], "multi-repository")
        self.assertEqual((root / "AGENTS.md").read_bytes(), before[Path("AGENTS.md")])
        self.assertEqual((root / "docs/README.md").read_bytes(), before[Path("docs/README.md")])
        self.assertTrue((root / "docs/runbooks/ai-environment.md").is_file())
        self.assertTrue((root / "bin/workspace-standard/transactions" / result["transaction_id"] / "plan.json").is_file())
        self.assertFalse(self.cli("check", root)["drift"])

    def test_adopt_preserves_existing_instruction_symlink(self):
        root = self.parent / "linked"
        root.mkdir()
        target = self.parent / "rules"
        target.write_text("Existing canonical rules")
        try:
            (root / "AGENTS.md").symlink_to(target)
        except OSError:
            self.skipTest("Symlink creation is unavailable on this filesystem")
        result = self.cli("adopt", root, "--apply")
        self.assertTrue(any(item["path"] == "AGENTS.md" for item in result["project_owned_files"]))
        self.assertTrue((root / "AGENTS.md").is_symlink())
        self.assertEqual(target.read_text(), "Existing canonical rules")

    def test_upgrade_corrupt_baseline_blocks_apply(self):
        root = self.parent / "baseline"
        self.cli("init", root, "--apply", cli=self.release("0.3.0"))
        baseline = root / "bin/workspace-standard/baseline/AGENTS.md"
        baseline.write_text("corrupted")
        state = (root / STATE).read_bytes()
        result = self.cli("upgrade", root, "--apply", status=1)
        self.assertTrue(any(item["reason"] == "installed baseline missing or changed" for item in result["conflicts"]))
        self.assertEqual((root / STATE).read_bytes(), state)

    def test_adopt_rollback_preserves_original_files(self):
        root = self.parent / "legacy"
        root.mkdir()
        (root / "AGENTS.md").write_text("# Existing\n")
        result = self.cli("adopt", root, "--apply")
        self.cli("rollback", root, "--transaction", result["transaction_id"], "--apply")
        self.assertFalse((root / STATE).exists())
        self.assertFalse((root / "CLAUDE.md").exists())
        self.assertEqual((root / "AGENTS.md").read_text(), "# Existing\n")

    def test_git_root_rollback_does_not_expose_private_journal(self):
        root = self.parent / "legacy-git"
        root.mkdir()
        subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
        (root / "AGENTS.md").write_text("# Existing\n")
        before = subprocess.check_output(["git", "-C", str(root), "status", "--porcelain"])
        exclude = (root / ".git/info/exclude").read_bytes()
        result = self.cli("adopt", root, "--profile", "single-repository", "--apply")
        identifier = result["transaction_id"]
        self.assertTrue((root / ".git/workspace-standard-migrations/transactions" / identifier / "plan.json").exists())
        self.cli("rollback", root, "--transaction", identifier, "--apply")
        self.assertEqual((root / ".git/info/exclude").read_bytes(), exclude)
        self.assertEqual(subprocess.check_output(["git", "-C", str(root), "status", "--porcelain"]), before)

    def test_upgrade_old_release_and_local_edits(self):
        for version in ("0.2.0", "0.3.0"):
            with self.subTest(version=version):
                root = self.parent / ("project-" + version)
                self.cli("init", root, "--name", "Project custom name", "--apply", cli=self.release(version))
                path = root / "AGENTS.md"
                path.write_bytes(path.read_text().replace("# Project custom name", "# Local project name").replace("\n", "\r\n").encode())
                before = path.read_bytes()
                old_state = (root / STATE).read_bytes()
                plan = self.cli("upgrade", root)
                self.assertEqual(plan["source_version"], version)
                self.assertEqual(path.read_bytes(), before)
                self.assertEqual((root / STATE).read_bytes(), old_state)
                self.assertIn("0.3.0-to-0.4.0", plan["migration_ids"])
                result = self.cli("upgrade", root, "--apply")
                self.assertEqual(result["status"], "applied")
                self.assertIn("# Local project name", path.read_text())
                self.assertIn("ai-environment.md", path.read_text())
                self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))
                state = json.loads((root / STATE).read_text())
                self.assertEqual(state["target_version"], (KIT / "VERSION").read_text().strip())
                self.assertIsNone(state["adopted_version"])
                drift = self.cli("check", root, status=1)["drift"]
                self.assertIn({"path": "AGENTS.md", "status": "locally modified"}, drift)
                self.cli("rollback", root, "--transaction", result["transaction_id"], "--apply")
                self.assertEqual(path.read_bytes(), before)
                self.assertEqual((root / STATE).read_bytes(), old_state)
                self.assertFalse((root / "docs/runbooks/ai-environment.md").exists())

    def test_upgrade_company_and_explicit_association(self):
        company = self.parent / "company"
        old = self.release("0.3.0")
        self.cli("init", company, "--profile", "company", "--apply", cli=old)
        project = company / "project"
        self.cli("init", project, "--apply", cli=old)
        self.cli("upgrade", company, "--apply")
        self.cli("upgrade", project, "--apply")
        state = json.loads((project / STATE).read_text())
        self.assertEqual(state["company"]["relative_root"], "..")
        self.assertFalse(self.cli("check", project)["drift"])
        policy = company / "docs/runbooks/company-policy.md"
        policy.write_text(policy.read_text() + "\nCompany policy change\n")
        self.assertTrue(self.cli("check", project, status=1)["drift"])
        self.cli("upgrade", project, "--accept-company", "--apply")
        self.assertFalse(self.cli("check", project)["drift"])

    def test_upgrade_legacy_windows_company_links_from_0_8_0(self):
        old = self.release("0.8.0")
        company = self.parent / "company"
        project = company / "project"
        self.cli("init", company, "--profile", "company", "--apply", cli=old)
        self.cli("init", project, "--with", "workspace-transfer", "--apply", cli=old)
        state_path = project / STATE
        state = json.loads(state_path.read_text())
        entry = next(item for item in state["managed_files"] if item["path"] == "AGENTS.md")
        baseline = project / entry["baseline_path"]
        agent = project / "AGENTS.md"
        legacy = baseline.read_bytes().replace(b"docs/runbooks/company-policy.md", b"docs\\runbooks\\company-policy.md")
        legacy = legacy.replace(b"docs/reference/company-resources.md", b"docs\\reference\\company-resources.md")
        baseline.write_bytes(legacy)
        agent.write_bytes(legacy.replace(b"# project", b"# Local project"))
        entry["baseline_sha256"] = hashlib.sha256(legacy).hexdigest()
        state_path.write_text(json.dumps(state))
        plan = self.cli("upgrade", project, "--apply")
        self.assertEqual(plan["migration_ids"], ["0.8.0-to-0.8.1", "0.8.1-to-0.9.0", "0.9.0-to-1.0.0"])
        self.assertIn("# Local project", agent.read_text())
        self.assertIn("../docs/runbooks/company-policy.md", agent.read_text())
        self.assertIn("../docs/reference/company-resources.md", agent.read_text())
        after = state_path.read_bytes()
        self.assertIn("already at requested release", self.cli("upgrade", project, status=1)["operation"])
        self.assertEqual(state_path.read_bytes(), after)

    def test_project_adopted_before_company_exists(self):
        company = self.parent / "company"
        project = company / "project"
        self.cli("init", project, "--apply", cli=self.release("0.2.0"))
        self.cli("init", company, "--profile", "company", "--apply")
        self.cli("upgrade", project, "--accept-company", "--apply")
        state = json.loads((project / STATE).read_text())
        self.assertEqual(state["company"]["relative_root"], "..")
        self.assertIn("../docs/runbooks/company-policy.md", (project / "AGENTS.md").read_text())
        self.assertFalse(self.cli("check", project)["drift"])

    def test_conflicting_upgrade_no_mutation(self):
        root = self.parent / "conflict"
        self.cli("init", root, "--apply", cli=self.release("0.3.0"))
        file = root / "AGENTS.md"
        file.write_text(file.read_text() + "\nMy local ending\n")
        before = file.read_bytes()
        state = (root / STATE).read_bytes()
        result = self.cli("upgrade", root, "--apply", status=1)
        self.assertTrue(any(item["path"] == "AGENTS.md" for item in result["conflicts"]))
        self.assertEqual(file.read_bytes(), before)
        self.assertEqual((root / STATE).read_bytes(), state)
        self.assertFalse((root / "bin/workspace-standard/active.json").exists())

    def test_resume_interrupted_and_reverse(self):
        root = self.parent / "interrupted"
        root.mkdir()
        (root / "first.txt").write_bytes(b"before")
        changes = [journal.change(root, "first.txt", b"after"), journal.change(root, "second.txt", b"new")]
        identifier = journal.new_id()
        with journal.lock(root):
            journal.prepare(root, changes, identifier, "test")
            journal.apply_change(root, changes[0])
        self.assertEqual(self.cli("resume", root)["paths"][0]["status"], "after")
        self.cli("resume", root, "--apply")
        self.assertEqual((root / "second.txt").read_bytes(), b"new")
        (root / "second.txt").write_bytes(b"user changed")
        self.cli("rollback", root, "--transaction", identifier, "--apply", status=1)
        self.assertEqual((root / "first.txt").read_bytes(), b"after")
        self.assertEqual((root / "second.txt").read_bytes(), b"user changed")
        (root / "second.txt").write_bytes(b"new")
        with journal.lock(root):
            journal.create_exclusive(root / journal.ACTIVE, journal.json_bytes({
                "transaction_id": identifier, "direction": "rollback"}), 0o600)
            journal.apply_change(root, changes[1], reverse=True)
        self.cli("resume", root, "--apply")
        self.assertFalse((root / "second.txt").exists())
        self.assertEqual((root / "first.txt").read_bytes(), b"before")

    def test_finalize_rejects_stale_or_other_workspace_evidence(self):
        root = self.parent / "first"
        other = self.parent / "second"
        initialized = self.cli("init", root, "--apply")
        self.cli("init", other, "--apply")
        evidence = {area: {"status": "passed", "evidence": "synthetic fixture"}
                    for area in ("codex", "claude", "project")}
        evidence.update(target_version=initialized["target_version"], acceptance_id=initialized["acceptance_id"])
        relative = Path("bin/workspace-standard/verification.json")
        (root / relative).write_text(json.dumps(evidence))
        (other / relative).write_text(json.dumps(evidence))
        other_before = (other / STATE).read_bytes()
        self.cli("finalize", other, "--evidence", relative, "--apply", status=2)
        self.assertEqual((other / STATE).read_bytes(), other_before)
        self.cli("finalize", root, "--evidence", relative, "--apply")
        upgraded = self.cli("upgrade", root, "--with", "workspace-policy", "--apply")
        self.assertNotEqual(upgraded["acceptance_id"], initialized["acceptance_id"])
        self.assertEqual(self.cli("check", root)["acceptance_id"], upgraded["acceptance_id"])
        before = (root / STATE).read_bytes()
        self.cli("finalize", root, "--evidence", relative, "--apply", status=2)
        self.assertEqual((root / STATE).read_bytes(), before)
        evidence["acceptance_id"] = upgraded["acceptance_id"]
        evidence["target_version"] = "0.0.0"
        (root / relative).write_text(json.dumps(evidence))
        self.cli("finalize", root, "--evidence", relative, "--apply", status=2)
        self.assertEqual((root / STATE).read_bytes(), before)
        evidence["target_version"] = upgraded["target_version"]
        (root / relative).write_text(json.dumps(evidence))
        self.cli("finalize", root, "--evidence", relative, "--apply")
        self.assertEqual(json.loads((root / STATE).read_text())["status"], "ready")

    def test_old_acceptance_is_invalid_after_release_upgrade(self):
        root = self.parent / "old-project"
        old = self.release("0.8.1")
        self.cli("init", root, "--apply", cli=old)
        relative = Path("bin/workspace-standard/verification.json")
        evidence = {area: {"status": "passed", "evidence": "synthetic fixture"}
                    for area in ("codex", "claude", "project")}
        (root / relative).write_text(json.dumps(evidence))
        self.cli("finalize", root, "--evidence", relative, "--apply", cli=old)
        result = self.cli("upgrade", root, "--apply")
        self.assertEqual(result["migration_ids"], ["0.8.1-to-0.9.0", "0.9.0-to-1.0.0"])
        before = (root / STATE).read_bytes()
        self.cli("finalize", root, "--evidence", relative, "--apply", status=2)
        self.assertEqual((root / STATE).read_bytes(), before)
        evidence.update(target_version=result["target_version"], acceptance_id=result["acceptance_id"])
        (root / relative).write_text(json.dumps(evidence))
        self.cli("finalize", root, "--evidence", relative, "--apply")
        self.assertEqual(json.loads((root / STATE).read_text())["adopted_version"], result["target_version"])

    def test_finalize_selected_client_and_accept_counterpart_later(self):
        root = self.parent / "project"
        result = self.cli("init", root, "--apply")
        relative = Path("bin/workspace-standard/codex-verification.json")
        evidence = {"target_version": result["target_version"], "acceptance_id": result["acceptance_id"],
                    "codex": {"status": "passed", "evidence": "synthetic fixture"},
                    "project": {"status": "passed", "evidence": "synthetic fixture"}}
        (root / relative).write_text(json.dumps(evidence))
        before = (root / STATE).read_bytes()
        self.cli("finalize", root, "--evidence", relative, "--apply", status=2)
        self.assertEqual((root / STATE).read_bytes(), before)
        plan = self.cli("finalize", root, "--evidence", relative, "--client", "codex")
        self.assertEqual(plan["accepted_clients"], ["codex"])
        self.assertEqual(plan["deferred_clients"], ["claude"])
        self.assertEqual((root / STATE).read_bytes(), before)
        self.cli("finalize", root, "--evidence", relative, "--client", "codex", "--apply")
        state = json.loads((root / STATE).read_text())
        self.assertEqual(state["status"], "ready")
        self.assertEqual(state["adopted_version"], result["target_version"])
        self.assertEqual(state["clients"]["codex"]["status"], "passed")
        self.assertEqual(state["clients"]["claude"]["status"], "deferred")
        self.assertEqual(state["verification"][0]["clients"], ["codex"])
        self.assertEqual(self.cli("overview", root)["workspaces"][0]["clients"], state["clients"])
        other = Path("bin/workspace-standard/claude-verification.json")
        evidence.pop("codex")
        evidence["claude"] = {"status": "passed", "evidence": "synthetic fixture"}
        (root / other).write_text(json.dumps(evidence))
        self.cli("finalize", root, "--evidence", other, "--client", "claude", "--apply")
        state = json.loads((root / STATE).read_text())
        self.assertEqual(state["clients"]["codex"]["status"], "passed")
        self.assertEqual(state["clients"]["claude"]["status"], "passed")
        self.assertEqual([item["clients"] for item in state["verification"]], [["codex"], ["claude"]])
        self.cli("finalize", root, "--evidence", other, "--client", "claude", "--apply", status=2)

    def test_finalize_requires_explicit_evidence_and_review(self):
        root = self.parent / "existing"
        root.mkdir()
        (root / "AGENTS.md").write_text("# Existing project\n")
        result = self.cli("adopt", root, "--apply")
        transaction = result["transaction_id"]
        evidence = root / "bin/workspace-standard/verification.json"
        evidence.write_text(json.dumps({"target_version": result["target_version"], "acceptance_id": result["acceptance_id"],
                                        "codex": {"status": "passed", "evidence": "synthetic test"}}))
        self.cli("finalize", root, "--evidence", evidence.relative_to(root), "--apply", status=2)
        complete = {area: {"status": "passed", "evidence": "synthetic fixture"} for area in ("codex", "claude", "project")}
        complete.update(target_version=result["target_version"], acceptance_id=result["acceptance_id"])
        evidence.write_text(json.dumps(complete))
        self.cli("finalize", root, "--evidence", evidence.relative_to(root), "--apply", status=1)
        complete["reviewed_paths"] = ["AGENTS.md"]
        evidence.write_text(json.dumps(complete))
        self.cli("finalize", root, "--evidence", evidence.relative_to(root), "--apply")
        state = json.loads((root / STATE).read_text())
        self.assertEqual(state["status"], "ready")
        self.assertEqual(state["adopted_version"], (KIT / "VERSION").read_text().strip())
        self.assertTrue(state["completed_migrations"])
        self.cli("rollback", root, "--transaction", transaction, "--apply", status=1)
        self.assertEqual(json.loads((root / STATE).read_text())["status"], "ready")


if __name__ == "__main__":
    unittest.main()
