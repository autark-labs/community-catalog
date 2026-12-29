import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from io import BytesIO

from catalog import ROOT, catalog, plan, verify_registry


def example():
    return json.loads((ROOT / "apps/it-tools/manifest.json").read_text())


class CatalogTests(TestCase):
    def test_review_plan_preserves_limits(self):
        app = example()
        app.update(folders=[{"name": "state", "target": "/data"}],
                   settings=["TITLE"], secrets=["ADMIN_KEY"])
        result = plan(app)
        self.assertFalse(result["privileged"])
        self.assertEqual(result["support"], "Community")
        self.assertEqual(set(result["capabilities"].values()), {"unknown"})
        self.assertEqual(result["web"]["bind"], "127.0.0.1")
        self.assertEqual(result["network"], "bridge")
        self.assertEqual(result["secretReferences"], ["ADMIN_KEY"])
        self.assertTrue(result["image"].endswith("@" + app["image"]["digest"]))
        self.assertEqual(result["mounts"], [{"managedFolder": "state", "containerPath": "/data"}])
        self.assertTrue(result["retainDataOnRemoval"])

    def test_only_declarative_inputs(self):
        for field, value in [
            ("privileged", True), ("compose", "services: {}"), ("command", "start"),
            ("script", "install.sh"), ("network", "host"), ("support", "Autark Verified"),
            ("source", "https://name:pass@example.org/app"), ("setup", "file:///tmp/setup"),
            ("secrets", ["KEY=value"]), ("settings", [{"TOKEN": "secret"}]),
            ("web", {"port": 80, "protocol": "http", "bind": "0.0.0.0"}),
            ("web", {"port": 65536, "protocol": "http"}),
            ("probe", "//unknown"), ("id", "app\n"), ("id", "../dir"),
            ("folders", [{"name": "db", "target": "/data", "host": "/var/run/docker.sock"}]),
            ("folders", [{"name": "db", "target": "/var/run/docker.sock"}]),
            ("folders", [{"name": "../db", "target": "/data"}]),
            ("folders", [{"name": "db", "target": "/data/../etc"}]),
            ("folders", [{"name": "a", "target": "/data"}, {"name": "b", "target": "/data/log"}]),
        ]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                plan({**example(), field: value})

    def test_images_require_pins_and_supported_platforms(self):
        for key, value in [("version", "latest"), ("digest", ""), ("architectures", ["unknown"]),
                           ("repository", "../test"), ("repository", "evil.org/app/repo")]:
            app = example()
            app["image"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                plan(app)

    def test_independent_contribution_then_withdrawal(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            directory = root / "apps/sample"
            directory.mkdir(parents=True)
            path = directory / "manifest.json"
            path.write_text(json.dumps({**example(), "id": "sample"}))
            self.assertEqual(list(catalog(root)), ["sample"])
            path.write_text(json.dumps(example()))
            with self.assertRaises(ValueError):
                catalog(root)
            path.write_text('{"id":"sample","id":"sample"}')
            with self.assertRaisesRegex(ValueError, "duplicate"):
                catalog(root)
            path.unlink()
            path.symlink_to(ROOT / "apps/it-tools/manifest.json")
            with self.assertRaises(ValueError):
                catalog(root)
            path.unlink()
            directory.rmdir()
            self.assertEqual(catalog(root), {})

    @patch("catalog.urlopen")
    def test_registry_pin_and_architecture_must_match(self, fetch):
        image = example()["image"]
        metadata = {"digest": image["digest"], "images": [{"os": "linux", "architecture": "amd64"}]}
        fetch.return_value = BytesIO(json.dumps(metadata).encode())
        with self.assertRaisesRegex(ValueError, "architecture"):
            verify_registry(image)
        metadata["images"].append({"os": "linux", "architecture": "arm64"})
        fetch.return_value = BytesIO(json.dumps(metadata).encode())
        verify_registry(image)
        metadata["digest"] = "changed"
        fetch.return_value = BytesIO(json.dumps(metadata).encode())
        with self.assertRaisesRegex(ValueError, "digest"):
            verify_registry(image)
