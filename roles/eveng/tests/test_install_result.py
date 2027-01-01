import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml


class InstallResultTest(unittest.TestCase):
    def test_system_configuration_runs_after_either_install(self):
        setup = Path(__file__).resolve().parents[1] / "tasks/setup.yml"
        tasks = {task["name"]: task for task in yaml.safe_load(setup.read_text())}
        installs = []
        for name in ("Install EVE-NG package (blocking)", "Wait for EVE-NG package install (async)"):
            install = tasks[name]
            installs.append({
                "name": name,
                "ansible.builtin.debug": {"msg": "Fixture installed the package"},
                "register": install["register"],
                "when": install["when"],
                "changed_when": True,
            })
        for required, async_install in ((True, False), (True, True), (False, False)):
            with self.subTest(required=required, async_install=async_install), TemporaryDirectory() as tmp:
                playbook = Path(tmp) / "install-result.json"
                playbook.write_text(json.dumps([{
                    "hosts": "localhost",
                    "connection": "local",
                    "gather_facts": False,
                    "vars": {"_eveng_install_required": required, "eveng_install_async": async_install},
                    "tasks": [*installs, {
                        "name": "Record that system configuration would run",
                        "ansible.builtin.set_fact": {"configured": True},
                        "when": tasks["Configure system"]["when"],
                    }, {
                        "ansible.builtin.assert": {"that": ["configured | default(false) == _eveng_install_required"]},
                    }],
                }]))
                result = subprocess.run(
                    ["ansible-playbook", "-i", "localhost,", str(playbook)],
                    capture_output=True, text=True, check=False, timeout=30,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
