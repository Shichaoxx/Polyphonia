"""验证默认配置、包资源与配置写回 / Verify defaults, packaged resources, and configuration writes."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from polyphonia.config import load_config, save_config
from polyphonia.hub import PolyphoniaHub

BUILTINS = {"codex", "antigravity", "claude-code", "kimi-code", "qcoder", "dsh", "gemini-cli", "pi", "hermes"}


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.directory / "config" / "config.yaml"

    def test_zero_config_defaults(self):
        config = load_config(self.path)
        self.assertEqual(list(config.hosts), ["local"])
        self.assertEqual(set(config.adapters), BUILTINS)
        self.assertTrue(all(item.builtin for item in config.adapters.values()))
        self.assertFalse(self.path.exists())

    def test_yaml_round_trip_and_search_priority(self):
        self.path.parent.mkdir()
        self.path.write_text(
            "defaults:\n  connect_timeout_sec: 12\nhosts:\n"
            "  - {name: stage, kind: ssh, ssh_target: stage.example, allowed_repos: [/srv/project]}\n"
            "adapters:\n  kimi-code: {enabled: false, adapter_file: adapters/kimi-code.yaml}\n",
            encoding="utf-8",
        )
        with patch.dict(os.environ, {"POLYPHONIA_CONFIG": str(self.path)}):
            config = load_config()
            self.assertEqual(config.hosts["stage"].connect_timeout_sec, 12)
            self.assertFalse(config.adapters["kimi-code"].enabled)
            self.assertEqual(config.adapters["kimi-code"].binary, "kimi")
            self.assertEqual(list(load_config(self.directory / "absent").hosts), ["local"])
            save_config(config)
            self.assertEqual(load_config(), config)

    def test_builtin_cli_contracts(self):
        specs = load_config(self.path).adapters
        for name, binary in {
            "claude-code": "claude", "kimi-code": "kimi", "qcoder": "qcoder", "dsh": "dsh",
            "gemini-cli": "gemini", "pi": "pi", "hermes": "hermes",
        }.items():
            with self.subTest(name=name):
                self.assertEqual(specs[name].binary, binary)
                self.assertEqual(specs[name].adapter_file, f"adapters/{name}.yaml")
                self.assertTrue(specs[name].read_only_args)
                self.assertTrue(specs[name].homepage)
        self.assertEqual(specs["claude-code"].read_only_args, ["-p", "--permission-mode", "plan"])
        self.assertEqual(specs["claude-code"].write_args, ["-p"])

    def test_custom_adapter_and_toggle_persist(self):
        self.path.parent.mkdir()
        (self.path.parent / "custom.yaml").write_text(
            "name: custom\nbinary: helper\nread_only_args: [inspect]\nwrite_args: [update]\n",
            encoding="utf-8",
        )
        hub = PolyphoniaHub(self.path, self.directory / "db.sqlite")
        spec = hub.add_adapter({"name": "custom", "adapter_file": "custom.yaml"})
        self.assertEqual(spec["read_only_args"], ["inspect"])
        self.assertFalse(spec["builtin"])
        self.assertFalse(hub.toggle_adapter("custom")["enabled"])
        self.assertFalse(load_config(self.path).adapters["custom"].enabled)
        self.assertTrue(hub.toggle_adapter("custom", True)["enabled"])
        self.assertTrue(load_config(self.path).adapters["custom"].enabled)

    def test_block_config_read_through_credential_symlink(self):
        fake = self.directory / "auth.json"
        fake.touch()
        alias = self.directory / "configuration.yaml"
        alias.symlink_to(fake)
        with patch.object(Path, "open", side_effect=AssertionError("File must not be opened")):
            with self.assertRaisesRegex(ValueError, "Credential files"):
                load_config(alias)
