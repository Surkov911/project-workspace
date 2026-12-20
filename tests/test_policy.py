import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]


class WorkspacePolicyTest(unittest.TestCase):
    def test_upgrade_registration_and_hook_decisions(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'workspace'
            def run(script, *args, event=None):
                return subprocess.run([sys.executable, str(script), *map(str, args)], input=json.dumps(event) if event else None, text=True, capture_output=True, check=True).stdout
            run(KIT / 'releases/0.6.0/bin/workspace.py', 'init', root, '--apply')
            run(KIT / 'bin/workspace.py', 'upgrade', root, '--with', 'workspace-policy', '--apply')
            hooks = root / 'bin/hooks'
            (hooks / 'policy.local.json').write_bytes((hooks / 'policy.example.json').read_bytes())
            native = root / '.claude/settings.json'
            native.parent.mkdir(exist_ok=True)
            native.write_text(json.dumps({'permissions': {'deny': ['Bash(example)']}, 'hooks': {'PreToolUse': [{'matcher': 'Write', 'hooks': [{'type': 'command', 'command': 'example'}]}]}}))
            run(hooks / 'configure.py')
            self.assertFalse((root / '.codex/hooks.json').exists())
            run(hooks / 'configure.py', '--apply')
            run(hooks / 'configure.py', '--apply')
            settings = json.loads(native.read_text())
            self.assertEqual(len(settings['hooks']['PreToolUse']), 2)
            self.assertEqual(settings['permissions']['deny'], ['Bash(example)'])
            for command in ['git -C api push --force-with-lease', 'git reset --hard', 'git clean -fd', 'git branch -D example', 'git push origin :example', 'git status && git push -f', 'git status\ngit push -f', "cat <<'EOF'\nexample\nEOF\ngit push -f"]:
                output = run(hooks / 'policy.py', event={'tool_name': 'Bash', 'tool_input': {'command': command}})
                self.assertEqual(json.loads(output)['hookSpecificOutput']['permissionDecision'], 'deny', command)
            for command in ['git status', 'git clean -nfd', 'echo "git reset --hard"', 'echo ";" git reset --hard', '# git reset --hard\ngit status', "cat <<'EOF'\ngit reset --hard\nEOF\ngit status"]:
                self.assertEqual(run(hooks / 'policy.py', event={'tool_name': 'Bash', 'tool_input': {'command': command}}), '')
            output = run(hooks / 'policy.py', event={'tool_name': 'PowerShell', 'tool_input': {'command': r"& 'C:\Program Files\Git\cmd\git.exe' push --force"}})
            self.assertEqual(json.loads(output)['hookSpecificOutput']['permissionDecision'], 'deny')
            output = run(hooks / 'policy.py', event={'tool_name': 'Write', 'cwd': str(root), 'tool_input': {'file_path': 'api/.env'}})
            self.assertEqual(json.loads(output)['hookSpecificOutput']['permissionDecision'], 'deny')
            self.assertEqual(run(hooks / 'policy.py', event={'tool_name': 'apply_patch', 'cwd': str(root), 'tool_input': {'command': '*** Begin Patch\n*** Add File: api/example.py\n+x\n*** End Patch'}}), '')
            run(hooks / 'configure.py', '--disable', '--apply')
            self.assertEqual(len(json.loads(native.read_text())['hooks']['PreToolUse']), 1)

    def test_upgrade_pending_workspace_preserves_registration_and_validates_policy(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "workspace with spaces"
            def run(script, *args, check=True):
                return subprocess.run([sys.executable, str(script), *map(str, args)], text=True, capture_output=True, check=check)
            run(KIT / "releases/0.7.0/bin/workspace.py", "init", root, "--with", "workspace-policy", "--apply")
            hooks = root / "bin/hooks"
            local = hooks / "policy.local.json"
            local.write_bytes((hooks / "policy.example.json").read_bytes())
            run(hooks / "configure.py", "--apply")
            codex = root / ".codex/hooks.json"
            claude = root / ".claude/settings.json"
            previous = {path: path.read_bytes() for path in (local, codex, claude)}
            upgrade = json.loads(run(KIT / "bin/workspace.py", "upgrade", root, "--apply").stdout)
            self.assertIn("0.7.0-to-0.8.0", upgrade["migration_ids"])
            self.assertEqual(previous, {path: path.read_bytes() for path in previous})
            diagnostics = json.loads(run(hooks / "diagnose.py").stdout)
            self.assertEqual(diagnostics["policy"], "valid")
            self.assertEqual(diagnostics["registration"], {"codex": "review_required", "claude": "review_required"})
            local.write_text("{}")
            self.assertNotEqual(run(hooks / "configure.py", "--apply", check=False).returncode, 0)
            self.assertEqual(codex.read_bytes(), previous[codex])
            self.assertEqual(claude.read_bytes(), previous[claude])
            local.write_bytes(previous[local])
            run(hooks / "configure.py", "--apply")
            diagnostics = json.loads(run(hooks / "diagnose.py").stdout)
            self.assertEqual(diagnostics["registration"], {"codex": "registered", "claude": "registered"})
            unchanged = json.loads(run(hooks / "configure.py", "--apply").stdout)
            self.assertEqual([item["action"] for item in unchanged["changes"]], ["unchanged", "unchanged"])
            state = json.loads((root / "bin/workspace-standard/state.json").read_text())
            self.assertEqual(state["status"], "in_progress")
            self.assertEqual(state["target_version"], (KIT / "VERSION").read_text().strip())
            codex.unlink()
            run(hooks / "configure.py", "--client", "codex", "--disable", "--apply")
            self.assertFalse(codex.exists())

    def test_native_discovery_summary_omits_effective_config_and_commands(self):
        source = KIT / "components/workspace-policy"
        script = '''
import json
from diagnose import summarize_native
config = {"config": {"private": "fixture-sensitive-value"}, "layers": [{"name": {"type": "project"}, "disabledReason": "trust required"}]}
listing = {"data": [{"hooks": [], "errors": []}]}
assert summarize_native(config, listing)["status"] == "project_config_disabled"
config["layers"] = []
assert summarize_native(config, listing)["status"] == "not_discovered"
listing["data"][0]["hooks"] = [{"statusMessage": "Project Workspace policy", "command": "fixture-sensitive-value", "enabled": True, "trustStatus": "untrusted"}]
assert summarize_native(config, listing)["status"] == "review_required"
listing["data"][0]["hooks"][0]["trustStatus"] = "trusted"
print(json.dumps(summarize_native(config, listing)))
'''
        result = subprocess.run([sys.executable, "-c", script], cwd=source, text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(result.stdout)["status"], "discovered")
        self.assertNotIn("fixture-sensitive-value", result.stdout)


if __name__ == '__main__':
    unittest.main()
