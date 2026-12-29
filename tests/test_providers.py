import hashlib
import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from catalog import registry, require_supported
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
                       dict(volumes=[dict(path="/music/other")]), dict(env_vars=[dict(name="PUID")]),
                       dict(env_vars=[dict(name=key) for key in ("PUID", "PGID", "TZ", "DB_HOST")]),
                       dict(devices=[]), dict(hostname={"optional": False})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                draft(LSIO, [dict(FEED, config={**FEED["config"], **change})])
        for feed in ([], [dict(FEED, deprecated=True)], [dict(FEED, stable=False)], [FEED, FEED]):
            with self.assertRaises(ValueError):
                draft(LSIO, feed)
        for spec in (dict(LSIO, folders=[]), dict(HUB, repository="../app"), dict(HUB, version="latest"),
                     dict(HUB, settings=["PUID"]), dict(HUB, id="custom-example"), dict(HUB, command="run"),
                     dict(HUB, settings=["PUID=0", "PGID"]), dict(HUB, registry="other.test"),
                     dict(HUB, settings=["PUID", "PGID", "PATH"]), dict(HUB, registry=None)):
            with self.assertRaises(ValueError):
                draft(spec, [FEED])
        lookup.assert_not_called()

    def test_linuxserver_settings_and_media_are_managed(self, lookup):
        config = dict(FEED["config"], env_vars=[dict(name=key) for key in ("TZ", "PGID", "PUID")],
                      volumes=[dict(path="/config"), dict(path="/music"), dict(path="/downloads")])
        feed = [dict(FEED, config=config)]
        plan = require_supported(draft(LSIO, feed))
        self.assertEqual(plan["managedEnvironment"], {"PUID": "1000", "PGID": "1000", "TZ": "Etc/UTC"})
        self.assertEqual([item["managedFolder"] for item in plan["mounts"]], ["state", "music", "downloads"])
        with self.assertRaises(ValueError):
            draft(dict(LSIO, settings=[]), feed)

    def test_ghcr_uses_explicit_public_registry(self, lookup):
        app = draft(dict(HUB, registry="ghcr.io", settings=["PUID", "PGID"]), [])
        self.assertEqual(require_supported(app)["image"], "ghcr.io/library/sample@" + TAG["digest"])
        self.assertEqual(require_supported(app)["managedEnvironment"], {"PUID": "1000", "PGID": "1000"})
        self.assertNotIn("registry", draft(HUB, [])["image"])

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


class PublicRegistryTests(TestCase):
    @patch("catalog.build_opener")
    def test_ghcr_checks_index_bytes_and_rejects_single_platform_manifest(self, opener):
        def fetch(doc, digest=None):
            body = json.dumps(doc).encode()
            response = BytesIO(body)
            response.headers = {"Docker-Content-Digest": digest or "sha256:" + hashlib.sha256(body).hexdigest()}
            opener.return_value.open.side_effect = [BytesIO(b'{"token":"anonymous"}'), response]
            return registry(dict(registry="ghcr.io", repository="project/sample", version="1.2.3"))

        platform = {"os": "linux", "architecture": "amd64"}
        index = dict(mediaType="application/vnd.oci.image.index.v1+json", manifests=[dict(platform=platform)])
        self.assertEqual(fetch(index)["images"], [platform])
        request = opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://ghcr.io/v2/project/sample/manifests/1.2.3")
        with self.assertRaisesRegex(ValueError, "digest"):
            fetch(index, "incorrect")
        with self.assertRaisesRegex(ValueError, "platform index"):
            fetch(dict(index, mediaType="application/vnd.oci.image.manifest.v1+json"))
