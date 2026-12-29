import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from providers import draft, stage

BASE = dict(id="sample", name="Sample", description="Example", version="1.2.3")
HUB = dict(BASE, repository="library/sample", source="https://example.org/app",
           setup="https://example.org/setup", web={"protocol": "http", "port": 8080}, folders=[])
LSIO = dict(BASE, repository="linuxserver/sample")
FEED = dict(name="sample", stable=True, deprecated=False,
            config=dict(ports=[dict(internal="8080", desc="Web UI")],
                        volumes=[dict(path="/config")], env_vars=[dict(name="TZ", optional=True)]))
TAG = dict(digest="sha256:" + "a" * 64, images=[
    dict(os="linux", architecture="amd64"), dict(os="linux", architecture="arm64"),
    dict(os="windows", architecture="amd64"), dict(os="unknown", architecture="unknown")])


@patch("recipe.registry", return_value=TAG)
class ProviderTests(TestCase):
    def test_resolve_docker_official_publisher_and_linuxserver(self, lookup):
        for spec in (HUB, dict(HUB, repository="project/app"), LSIO):
            app = draft(spec, [FEED])
            self.assertEqual(app["image"], dict(repository=spec["repository"], version="1.2.3",
                                                digest=TAG["digest"], architectures=["amd64", "arm64"]))
            self.assertEqual(app["web"], HUB["web"])
        self.assertEqual(app["folders"], [dict(name="state", target="/config")])
        self.assertEqual(app["source"], "https://github.com/linuxserver/docker-sample")

    def test_never_guess_away_requirements(self, lookup):
        for change in (dict(ports=[]), dict(ports=FEED["config"]["ports"] * 2),
                       dict(ports=[dict(internal="443", desc="HTTPS")]),
                       dict(volumes=[dict(path="/music")]), dict(env_vars=[dict(name="PUID")]),
                       dict(devices=[]), dict(hostname={"optional": False})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                draft(LSIO, [dict(FEED, config={**FEED["config"], **change})])
        for feed in ([], [dict(FEED, deprecated=True)], [dict(FEED, stable=False)], [FEED, FEED]):
            with self.assertRaises(ValueError):
                draft(LSIO, feed)
        for spec in (dict(LSIO, folders=[]), dict(HUB, repository="../app"), dict(HUB, version="latest"),
                     dict(HUB, settings=["PUID"]), dict(HUB, id="custom-example"), dict(HUB, command="run")):
            with self.assertRaises(ValueError):
                draft(spec, [FEED])
        lookup.assert_not_called()

    def test_amd64_must_be_active(self, lookup):
        lookup.return_value = dict(TAG, images=[dict(TAG["images"][0], status="inactive"), *TAG["images"][1:]])
        with self.assertRaisesRegex(ValueError, "AMD64"):
            draft(HUB, [])

    @patch("providers.catalog", return_value={"existing": {"image": "repo@sha256:existing"}})
    def test_stage_keeps_valid_rows_and_never_replaces_files(self, catalog, lookup):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "out"
            rejected = stage([dict(HUB, id="existing"), HUB, HUB, dict(HUB, id="alias")], root)
            self.assertEqual(rejected, 3)
            self.assertEqual(list(root.iterdir()), [root / "sample"])
            self.assertEqual(json.loads((root / "sample/manifest.json").read_text()), draft(HUB, []))
            with self.assertRaises(FileExistsError):
                stage([HUB], root)
