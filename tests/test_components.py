import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import shutil
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
CLI = KIT / "bin/workspace.py"
sys.path.insert(0, str(KIT / "bin"))
import component_catalog as catalog
from workspace_files import WorkspaceError


class ComponentTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve() / "project"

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
        self.git(path, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "--allow-empty", "-qm", "Initial")
        return path

    def state(self):
        return json.loads((self.root / "bin/workspace-standard/state.json").read_text())

    def test_catalog_rejects_unsafe_and_duplicate_destinations(self):
        manifest = {"id": "fixture", "version": "1", "dependencies": [], "private_paths": [],
                    "files": {"../outside": ["docs/example.md"]}}
        with self.assertRaises(WorkspaceError):
            catalog.bundle([manifest])
        manifest["files"] = {"source.md": ["bin/workspace-standard/state.json"]}
        with self.assertRaises(WorkspaceError):
            catalog.bundle([manifest])
        manifest["files"] = {"source.md": ["docs/example.md"]}
        with self.assertRaises(WorkspaceError):
            catalog.bundle([manifest, dict(manifest, id="other")])

    def test_default_and_optional_components(self):
        self.cli("init", self.root, "--with", "agent-roles", "--with", "database-dbhub", "--apply")
        state = self.state()
        self.assertEqual(set(state["capabilities"]), {"core", "engineering-workflows",
                         "repository-navigation", "workspace-diagnostics", "agent-roles", "database-dbhub"})
        self.assertIn("agent-roles", state["components"])
        self.assertEqual((self.root / ".agents/skills/review/SKILL.md").read_bytes(),
                         (self.root / ".claude/skills/review/SKILL.md").read_bytes())
        self.assertTrue((self.root / ".codex/agents/researcher.toml").is_file())
        self.assertTrue((self.root / ".claude/agents/researcher.md").is_file())
        self.assertTrue((self.root / "docs/runbooks/engineering-standards.md").is_file())
        self.assertFalse(self.cli("check", self.root)["drift"])

    def test_component_exclusions_and_explicit_enable(self):
        self.cli("init", self.root, "--without", "engineering-workflows", "--with", "agent-roles",
                 "--apply", status=2)
        self.assertFalse(self.root.exists())
        self.cli("init", self.root, "--without", "engineering-workflows", "--apply")
        self.assertNotIn("engineering-workflows", self.state()["capabilities"])
        self.cli("upgrade", self.root, "--with", "agent-roles", status=2)
        self.cli("upgrade", self.root, "--with", "agent-roles", "--with", "engineering-workflows", "--apply")
        self.assertIn("agent-roles", self.state()["capabilities"])
        self.assertFalse(self.cli("check", self.root)["drift"])

    def test_company_profile_scope(self):
        self.cli("init", self.root, "--profile", "company", "--with", "repository-navigation", status=2)
        self.cli("init", self.root, "--profile", "company", "--with", "database-dbhub", "--apply")
        self.assertEqual(set(self.state()["capabilities"]), {"company-core", "workspace-diagnostics", "database-dbhub"})
        self.assertFalse(self.cli("check", self.root)["drift"])

    def test_repository_worktree_links(self):
        repo = self.repo(self.root / "services" / "api")
        self.cli("init", self.root, "--apply")
        rules = self.root / "docs/repository-rules/services/api/AGENTS.md"
        rules.parent.mkdir(parents=True)
        rules.write_text("# Actual repository rules\n")
        worktree = self.root / "task-wt"
        self.git(repo, "worktree", "add", "-qb", "fixture", str(worktree))
        helper = self.root / "bin/repositories/prepare-instructions.py"
        result = self.command(helper, worktree, "--workspace", self.root)
        self.assertEqual(result["original"], "services/api")
        self.assertFalse((worktree / "AGENTS.md").exists())
        self.command(helper, worktree, "--workspace", self.root, "--apply")
        if os.name == "nt":
            self.assertIn("# Actual repository rules", (worktree / "AGENTS.md").read_text())
            self.assertIn("@AGENTS.md", (worktree / "CLAUDE.md").read_text())
        else:
            self.assertEqual((worktree / "AGENTS.md").resolve(), rules)
            self.assertEqual((worktree / "CLAUDE.md").resolve(), rules)
        self.assertEqual(self.git(worktree, "check-ignore", "--", "AGENTS.md", "CLAUDE.md"),
                         "AGENTS.md\nCLAUDE.md")
        self.command(helper, worktree, "--workspace", self.root, "--apply")
        self.assertEqual(self.git(worktree, "status", "--porcelain"), "")

    def test_repository_tracked_instructions_preserved(self):
        repo = self.repo(self.root / "api")
        self.cli("init", self.root, "--apply")
        (repo / "AGENTS.md").write_text("# Tracked authority\n")
        self.git(repo, "add", "AGENTS.md")
        self.git(repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "Rules")
        helper = self.root / "bin/repositories/prepare-instructions.py"
        self.command(helper, repo, "--workspace", self.root, "--apply")
        self.assertEqual((repo / "AGENTS.md").read_text(), "# Tracked authority\n")
        if os.name == "nt":
            self.assertIn("@AGENTS.md", (repo / "CLAUDE.md").read_text())
        else:
            self.assertEqual((repo / "CLAUDE.md").resolve(), repo / "AGENTS.md")
        self.assertEqual(self.git(repo, "status", "--porcelain"), "")

    def test_diagnostics_and_dbhub_launcher(self):
        self.cli("init", self.root, "--with", "database-dbhub", "--apply")
        state = self.root / "docs/tasks/2026-12/TASK-1/state.md"
        state.parent.mkdir(parents=True)
        state.write_text("# TASK-1\n- Phase and risk: implementation\n")
        legacy = self.root / "docs/tasks/2026-12/TASK-2/state.md"
        legacy.parent.mkdir(parents=True)
        legacy.write_text("# TASK-2\n- **Статус** — запланировано.\n", encoding="utf-8")
        result = self.command(self.root / "bin/tasks/tasks-status.py", "--workspace", self.root)
        self.assertEqual(result[0]["phase"], "implementation")
        self.assertEqual(result[1]["phase"], "запланировано.")
        result = self.command(self.root / "bin/diagnostics/instruction-budget.py", "--workspace", self.root)
        self.assertTrue(any(item["path"] == "AGENTS.md" and item["status"] == "ok" for item in result["files"]))
        launcher = self.root / "bin/database/dbhub.py"
        process = subprocess.run([sys.executable, str(launcher), "--check"], capture_output=True)
        self.assertEqual(process.returncode, 2)
        runtime = self.root / "bin/mcp-servers/dbhub"
        package = runtime / "node_modules/@bytebase/dbhub/package.json"
        package.parent.mkdir(parents=True)
        package.write_text('{"version":"2.2.0","bin":{"dbhub":"test.js"}}')
        (runtime / "package-lock.json").write_text('{"packages":{"node_modules/@bytebase/dbhub":{"version":"2.2.0"}}}')
        (package.parent / "test.js").write_text("console.log(JSON.stringify({args:process.argv.slice(2),received:process.env.DBHUB_DSN==='synthetic',old_env:'FIXTURE_DSN' in process.env}));")
        if shutil.which("node") is None:
            self.skipTest("Node not installed")
        self.assertEqual(self.command(launcher, "--check")["version"], "2.2.0")
        environment = dict(os.environ, FIXTURE_DSN="synthetic")
        output = self.command(launcher, "--dsn-env", "FIXTURE_DSN", env=environment)
        self.assertTrue(output["received"])
        self.assertFalse(output["old_env"])
        self.assertIn("stdio", output["args"])
        self.assertTrue(output["args"][-1].endswith("dbhub-readonly.toml"))

    def test_portable_credential_providers(self):
        self.cli("init", self.root, "--with", "credentials", "--apply")
        config = self.root / "bin/credentials/credentials.local.json"
        config.write_text(json.dumps({"bindings": {
            "ENV_VALUE": {"provider": "environment", "name": "FIXTURE_SOURCE"},
            "COMMAND_VALUE": {"provider": "command", "argv": [sys.executable, "-c", "print('synthetic-command')"]},
        }}))
        env = dict(os.environ, FIXTURE_SOURCE="synthetic-env")
        tool = self.root / "bin/credentials/credential-env.py"
        result = self.command(tool, "--config", config, "--", sys.executable, "-c",
                              "import os,json;print(json.dumps({'provided':os.environ.get('ENV_VALUE')=='synthetic-env' and os.environ.get('COMMAND_VALUE')=='synthetic-command'}))", env=env)
        self.assertTrue(result["provided"])

    def test_copy_mode_refresh_and_local_edit_conflict(self):
        repo = self.repo(self.root / "api")
        self.cli("init", self.root, "--apply")
        rules = self.root / "docs/repository-rules/api/AGENTS.md"
        rules.parent.mkdir(parents=True)
        rules.write_text("# Initial rules\n")
        helper = self.root / "bin/repositories/prepare-instructions.py"
        self.command(helper, repo, "--mode", "copy", "--apply")
        agent = repo / "AGENTS.md"
        self.assertFalse(agent.is_symlink())
        self.assertIn("# Initial rules", agent.read_text())
        rules.write_text("# Updated rules\n")
        self.command(helper, repo, "--mode", "copy", "--apply")
        self.assertIn("# Updated rules", agent.read_text())
        agent.write_bytes((agent.read_text() + "Local change\n").replace("\n", "\r\n").encode())
        self.command(helper, repo, "--mode", "copy", "--apply", status=1)
        self.assertIn("Local change", agent.read_text())

    def test_release_upgrade_retains_known_ownership(self):
        old = self.root.parent / "old-kit"
        snapshot = KIT / "releases/0.4.0"
        if snapshot.is_dir():
            shutil.copytree(snapshot, old)
        else:
            archive = subprocess.check_output(["git", "-C", str(KIT), "archive", "v0.4.0"])
            old.mkdir()
            with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
                bundle.extractall(old)
        if os.name == "nt":
            fixture = json.loads((KIT / "tests/fixtures/v0.4.0-project.json").read_text())
            for relative, content in fixture.items():
                path = self.root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(bytes.fromhex(content))
        else:
            self.command(old / "bin/workspace.py", "init", self.root, "--apply")
        local = self.root / "AGENTS.md"
        local.write_text(local.read_text().replace("# project", "# Local title"))
        result = self.cli("upgrade", self.root, "--apply")
        self.assertIn("0.4.0-to-0.5.0", result["migration_ids"])
        self.assertIn("# Local title", local.read_text())
        self.assertIn("repository-navigation", self.state()["capabilities"])
        self.assertIn("engineering-workflows", self.state()["capabilities"])


if __name__ == "__main__":
    unittest.main()
