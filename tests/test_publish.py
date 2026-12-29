import base64
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from catalog import ROOT, catalog, require_supported
from publish import index, private_index, sign


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.recipe = json.loads((ROOT / "apps/it-tools/manifest.json").read_bytes())

    def test_drafts_outside_current_core_are_rejected(self):
        for extra in ({"settings": ["PUID"]}, {"secrets": ["TOKEN"]}, {"web": {"protocol": "https", "port": 443}},
                      {"folders": [{"name": "logs", "target": "/data"}]}, {"schemaVersion": 1.0}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                require_supported({**self.recipe, **extra})

    def test_generated_secrets_are_names_only(self):
        homebox = json.loads((ROOT / "apps/homebox/manifest.json").read_bytes())
        self.assertEqual(require_supported(homebox)["generatedSecrets"], ["HBOX_AUTH_API_KEY_PEPPER"])
        self.assertEqual(require_supported(self.recipe)["generatedSecrets"], [])
        for names in (None, ["PATH"], ["LD_PRELOAD"], ["APP_KEY=example"], ["APP_KEY", "APP_KEY"],
                      ["APP_KEY\n"], ["A" * 61 + "_KEY"], ["a_key"], [{"name": "APP_KEY"}],
                      [f"APP_{i}_SECRET" for i in range(9)]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                require_supported({**self.recipe, "generatedSecrets": names})

    def test_signed_bytes_preserve_exact_recipe_and_exclude_withdrawals(self):
        entries = {}
        catalog(ROOT, definitions=entries)
        data = index(entries, 2, 2000000000, ["withdrawn"])
        key = self.root / "key"
        pub = self.root / "pub"
        subprocess.run(["openssl", "genpkey", "-algorithm", "Ed25519", "-out", key], check=True)
        bundle, public = sign(data, key)
        obj = json.loads(bundle)
        self.assertEqual(base64.b64decode(obj["payload"]), data)
        self.assertEqual(base64.b64decode(json.loads(data)["definitions"]["it-tools"]), entries["it-tools"])
        pub.write_bytes(base64.b64decode(public))
        (self.root / "data").write_bytes(data)
        (self.root / "sig").write_bytes(base64.b64decode(obj["signature"]))
        subprocess.run(["openssl", "pkeyutl", "-verify", "-rawin", "-pubin", "-keyform", "DER",
                        "-inkey", pub, "-in", self.root / "data", "-sigfile", self.root / "sig"], check=True)
        for revoked in (["it-tools"], ["a", "a"], ["../invalid"]):
            with self.assertRaises(ValueError):
                index(entries, 3, 2000000000, revoked)

    @patch("publish.verify_registry")
    def test_custom_names_cannot_be_submitted_or_shadow_catalog(self, check):
        path = self.root / "apps/custom-test/manifest.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(self.recipe))
        with self.assertRaises(ValueError):
            private_index([path])
        path.write_text(json.dumps({**self.recipe, "id": "custom-test"}))
        with self.assertRaises(ValueError):
            catalog(self.root)
        self.assertEqual(list(json.loads(private_index([path]))["definitions"]), ["custom-test"])
        check.assert_called_once()
        with self.assertRaises(ValueError):
            private_index([path, path])
