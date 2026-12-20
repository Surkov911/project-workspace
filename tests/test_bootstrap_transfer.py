import hashlib
import io
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest import mock

KIT = Path(__file__).resolve().parents[1]
CLI = KIT / "bin/workspace.py"


class BootstrapTransferTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.parent = Path(self.temporary.name).resolve()
        self.root = self.parent / "workspace"

    def command(self, script, *args, status=0, env=None):
        result = subprocess.run([sys.executable, str(script), *map(str, args)],
                                capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return json.loads(result.stdout if status != 2 else result.stderr)

    def cli(self, *args, status=0):
        return self.command(CLI, *args, status=status)

    def git(self, path, *args):
        return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()

    def repo(self, path):
        path.mkdir(parents=True)
        self.git(path, "init", "-q", "-b", "main")
        (path / "app.txt").write_text("product")
        self.git(path, "add", "app.txt")
        self.git(path, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "Initial")
        return path

    def transfer(self, *args, status=0):
        return self.command(self.root / "bin/transfer/workspace-transfer.py", *args, status=status)

    def init(self, *components):
        options = [argument for component in components for argument in ("--with", component)]
        self.cli("init", self.root, *options, "--apply")

    def test_user_bootstrap_install_and_conflict(self):
        codex = self.parent / "codex"
        claude = self.parent / "claude"
        installer = KIT / "bin/install-bootstrap.py"
        arguments = ("--codex-skills", codex, "--claude-skills", claude)
        result = self.command(installer, *arguments)
        self.assertFalse(result["applied"])
        self.assertFalse(codex.exists())
        self.command(installer, *arguments, "--apply")
        first = codex / "project-bootstrap/SKILL.md"
        second = claude / "project-bootstrap/SKILL.md"
        self.assertEqual(first.read_bytes(), second.read_bytes())
        self.assertIn(KIT.as_posix(), first.read_text())
        repeat = self.command(installer, *arguments, "--apply")
        self.assertTrue(all(row["action"] == "unchanged" for row in repeat["actions"]))
        first.write_text(first.read_text() + "\nLocal instruction\n")
        self.command(installer, *arguments, "--apply", status=1)
        self.assertIn("Local instruction", first.read_text())

    def test_bootstrap_updates_only_its_managed_file_after_relocation(self):
        codex = self.parent / "codex"
        installer = KIT / "bin/install-bootstrap.py"
        arguments = ("--client", "codex", "--codex-skills", codex)
        self.command(installer, *arguments, "--apply")
        moved = self.parent / "new-kit"
        (moved / "bin").mkdir(parents=True)
        shutil.copyfile(installer, moved / "bin/install-bootstrap.py")
        (moved / "VERSION").write_text("0.6.1")
        result = self.command(moved / "bin/install-bootstrap.py", *arguments, "--apply")
        self.assertEqual(result["actions"][0]["action"], "update")
        self.assertIn(moved.as_posix(), (codex / "project-bootstrap/SKILL.md").read_text())

    def test_backup_restore_preserves_local_history_and_reports_relocation(self):
        first = self.repo(self.root / "services/api")
        second = self.repo(self.root / "web")
        self.init("workspace-transfer", "agent-roles")
        self.git(first, "branch", "local-feature")
        worktree = self.root / "task-wt"
        self.git(first, "worktree", "add", "-q", str(worktree), "local-feature")
        (first / "vendor").mkdir()
        (first / "vendor/checked-in.txt").write_text("tracked dependency")
        self.git(first, "add", "vendor/checked-in.txt")
        self.git(first, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "Tracked asset")
        (second / "node_modules").mkdir()
        (second / "node_modules/cache.txt").write_text("generated")
        (self.root / ".env").write_text("SYNTHETIC_NOT_ARCHIVED")
        (self.root / ".secrets").mkdir()
        (self.root / ".secrets/example").write_text("SYNTHETIC_NOT_ARCHIVED")
        (self.root / ".codex/config.toml").write_text(f'workspace = "{self.root.as_posix()}"\n')
        (self.root / "bin/memory/MEMORY.md").write_text("# Memory\nPrivate preference\n")
        archive = self.parent / "private.tar.gz"
        plan = self.transfer("backup", "--archive", archive)
        self.assertFalse(archive.exists())
        self.assertFalse(plan["conflicts"])
        self.assertIn("services/api/vendor", plan["retained_tracked_generated"])
        self.assertEqual(plan["omitted_worktrees"][0]["path"], "task-wt")
        self.transfer("backup", "--archive", archive, "--apply")
        destination = self.parent / "restored"
        self.transfer("restore", "--archive", archive, "--destination", destination)
        self.assertFalse(destination.exists())
        result = self.transfer("restore", "--archive", archive, "--destination", destination, "--apply")
        self.assertFalse(result["git_reconciliation"])
        self.assertIn(".codex/config.toml", result["relocation_review"])
        self.assertFalse((destination / "task-wt").exists())
        self.assertFalse((destination / "services/api/.git/worktrees").exists())
        self.assertFalse((destination / ".env").exists())
        self.assertFalse((destination / ".secrets").exists())
        self.assertFalse((destination / "web/node_modules").exists())
        self.assertTrue((destination / "services/api/vendor/checked-in.txt").is_file())
        self.assertTrue(self.git(destination / "services/api", "show-ref", "--verify", "refs/heads/local-feature"))
        self.assertIn("Private preference", (destination / "bin/memory/MEMORY.md").read_text())

    def test_dirty_linked_worktree_blocks_unless_explicitly_omitted(self):
        repo = self.repo(self.root / "api")
        self.init("workspace-transfer")
        worktree = self.root / "task-wt"
        self.git(repo, "worktree", "add", "-qb", "task", str(worktree))
        (worktree / "app.txt").write_text("uncommitted")
        archive = self.parent / "private.tar.gz"
        plan = self.transfer("backup", "--archive", archive, "--apply", status=1)
        self.assertFalse(archive.exists())
        self.assertTrue(any(item["path"] == "task-wt" for item in plan["conflicts"]))
        self.transfer("backup", "--archive", archive, "--omit-worktree", "task-wt", "--apply")
        self.assertEqual((worktree / "app.txt").read_text(), "uncommitted")

    def test_archive_corruption_and_existing_destination(self):
        self.init("workspace-transfer")
        archive = self.parent / "private.tar.gz"
        self.transfer("backup", "--archive", archive, "--apply")
        destination = self.parent / "existing"
        destination.mkdir()
        self.transfer("restore", "--archive", archive, "--destination", destination, "--apply", status=2)
        self.assertFalse(list(destination.iterdir()))
        archive.write_bytes(archive.read_bytes() + b"changed")
        other = self.parent / "new"
        self.transfer("restore", "--archive", archive, "--destination", other, "--apply", status=2)
        self.assertFalse(other.exists())

    def test_malicious_member_is_refused(self):
        self.init("workspace-transfer")
        archive = self.parent / "hostile.tar.gz"
        with tarfile.open(archive, "w:gz") as bundle:
            manifest = {"schema_version": 1, "source_root": "example", "original_repositories": [],
                        "omitted_worktrees": [], "entries": []}
            data = json.dumps(manifest).encode()
            item = tarfile.TarInfo("manifest.json")
            item.size = len(data)
            bundle.addfile(item, io.BytesIO(data))
            item = tarfile.TarInfo("../escape")
            item.size = 1
            bundle.addfile(item, io.BytesIO(b"x"))
        (self.parent / (archive.name + ".sha256")).write_text(hashlib.sha256(archive.read_bytes()).hexdigest())
        destination = self.parent / "restored"
        self.transfer("restore", "--archive", archive, "--destination", destination, "--apply", status=2)
        self.assertFalse(destination.exists())
        self.assertFalse((self.parent / "escape").exists())

    def test_company_backup_preserves_project_association(self):
        company = self.root
        self.cli("init", company, "--profile", "company", "--with", "workspace-transfer", "--apply")
        project = company / "application"
        self.repo(project / "api")
        self.cli("init", project, "--apply")
        archive = self.parent / "company.tar.gz"
        self.transfer("backup", "--archive", archive, "--apply")
        restored = self.parent / "restored-company"
        self.transfer("restore", "--archive", archive, "--destination", restored, "--apply")
        result = self.cli("check", restored / "application")
        self.assertFalse(result["drift"])
        self.assertEqual(result["company_dependency"]["relative_root"], "..")

    def test_relative_workspace_links_and_external_link_block(self):
        self.init("workspace-transfer")
        target = self.root / "docs/shared.md"
        target.write_text("shared")
        link = self.root / "alias.md"
        try:
            link.symlink_to(Path("docs/shared.md"))
        except OSError:
            self.skipTest("Symlink creation unavailable")
        outside = self.parent / "outside.txt"
        outside.write_text("outside")
        (self.root / "foreign").symlink_to(outside)
        archive = self.parent / "workspace.tar.gz"
        self.transfer("backup", "--archive", archive, "--apply", status=1)
        self.transfer("backup", "--archive", archive, "--exclude", "foreign", "--apply")
        restored = self.parent / "restored"
        self.transfer("restore", "--archive", archive, "--destination", restored, "--apply")
        self.assertEqual((restored / "alias.md").read_text(), "shared")

    def test_overview_stops_at_registered_projects(self):
        company = self.parent / "organization"
        self.cli("init", company, "--profile", "company", "--apply")
        child = company / "application"
        self.repo(child / "api")
        self.cli("init", child, "--apply")
        standalone = self.parent / "standalone"
        self.cli("init", standalone, "--apply")
        (self.parent / "unknown").mkdir()
        report = self.cli("overview", self.parent, "--check", "--include-unregistered")
        rows = {item["path"]: item for item in report["workspaces"]}
        self.assertEqual(set(rows), {"organization", "organization/application", "standalone", "unknown"})
        self.assertEqual(rows["organization"]["scope"], "company")
        self.assertEqual(rows["organization/application"]["drift_count"], 0)
        self.assertEqual(rows["unknown"]["status"], "unregistered candidate")

    def test_code_graph_launcher_sets_scoped_environment(self):
        self.init("code-graph")
        launch = self.root / "bin/code-graph/launch.py"
        spec = importlib.util.spec_from_file_location("graph_launcher_fixture", launch)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with mock.patch.object(module.sys, "argv", ["launch.py", "--binary", "fixture"]), mock.patch.object(module.shutil, "which", return_value="fixture-runtime"):
            if os.name == "nt":
                with mock.patch.object(module.subprocess, "run", return_value=mock.Mock(returncode=0)) as consumer:
                    module.main()
                    environment = consumer.call_args.kwargs["env"]
            else:
                with mock.patch.object(module.os, "execve") as consumer:
                    module.main()
                    environment = consumer.call_args.args[2]
        self.assertEqual(environment["CBM_CACHE_DIR"], str(self.root / "bin/code-graph/cache"))
        self.assertEqual(environment["CBM_ALLOWED_ROOT"], str(self.root))

    def test_upgrade_0_5_to_0_6_preserves_optional_components(self):
        old = KIT / "releases/0.5.0/bin/workspace.py"
        self.command(old, "init", self.root, "--with", "agent-roles", "--apply")
        (self.root / "AGENTS.md").write_text((self.root / "AGENTS.md").read_text() + "\nLocal convention\n")
        result = self.cli("upgrade", self.root, "--with", "workspace-transfer", "--with", "code-graph", "--apply")
        self.assertIn("0.5.0-to-0.6.0", result["migration_ids"])
        self.assertIn("Local convention", (self.root / "AGENTS.md").read_text())
        state = json.loads((self.root / "bin/workspace-standard/state.json").read_text())
        self.assertTrue({"agent-roles", "workspace-transfer", "code-graph"} <= set(state["capabilities"]))


if __name__ == "__main__":
    unittest.main()
