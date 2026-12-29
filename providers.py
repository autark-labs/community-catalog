"""Stage Community drafts from reviewed Docker Hub or GHCR tags and LinuxServer metadata."""
import argparse
import json
from pathlib import Path
import sys
from urllib.request import urlopen

from catalog import MANAGED, ROOT, catalog, unique_keys
from recipe import pin

LSIO = "https://api.linuxserver.io/api/v1/images?include_config=true"


def linuxserver(name, images):
    matches = [item for item in images if item["name"] == name]
    if len(matches) != 1 or matches[0]["stable"] is not True or matches[0]["deprecated"] is not False:
        raise ValueError("expected one stable, maintained LinuxServer image")
    config = matches[0]["config"]
    allowed = {"ports", "volumes", "env_vars", "application_setup", "readonly_supported", "nonroot_supported"}
    if "hostname" in config and config["hostname"].get("optional") is True:
        allowed.add("hostname")
    if config.keys() - allowed:
        raise ValueError("additional provider configuration needs review")
    required = {item["name"] for item in config.get("env_vars", []) if item.get("optional") is not True}
    if required and required != set(MANAGED):
        raise ValueError("required environment settings")
    ports = config["ports"]
    if len(ports) != 1 or not ports[0]["internal"].isdecimal() or "https" in ports[0]["desc"].lower():
        raise ValueError("review additional ports or protocol")
    paths = {"/config": "state", "/data": "data", "/music": "music", "/books": "books",
             "/comics": "comics", "/tv": "tv", "/downloads": "downloads", "/attachments": "attachments"}
    folders = []
    for volume in config.get("volumes", []):
        target = volume["path"]
        if target not in paths:
            raise ValueError("review additional storage")
        folders.append({"name": paths[target], "target": target})
    source = "https://github.com/linuxserver/docker-" + name
    result = dict(web=dict(protocol="http", port=int(ports[0]["internal"])), folders=folders,
                  source=source, setup=source + "#application-setup")
    if required:
        result["settings"] = MANAGED
    return result


def draft(spec, images):
    app = dict(spec)
    repository = app.pop("repository")
    version = app.pop("version")
    registry = app.pop("registry", "docker.io")
    if not isinstance(repository, str) or not isinstance(version, str):
        raise ValueError("expected repository and version strings")
    if registry == "docker.io" and repository.startswith("linuxserver/"):
        derived = linuxserver(repository.split("/", 1)[1], images)
        if derived.keys() & app.keys():
            raise ValueError("do not override LinuxServer metadata")
        app.update(derived)
    if {"schemaVersion", "image"} & app.keys():
        raise ValueError("do not supply generated fields")
    app = {"schemaVersion": 1, "settings": [], "secrets": [], **app}
    if not isinstance(app["id"], str) or app["id"].startswith("custom-"):
        raise ValueError("invalid or reserved ID")
    app = pin(app, repository, version, registry)
    if "amd64" not in app["image"]["architectures"]:
        raise ValueError("missing Linux AMD64 build")
    return app


def stage(specs, output):
    if not isinstance(specs, list) or not 1 <= len(specs) <= 200:
        raise ValueError("supply a list of 1 to 200 recipes")
    if output.resolve().is_relative_to(ROOT / "apps"):
        raise ValueError("stage outside apps")
    existing = catalog(ROOT)
    seen = set(existing)
    digests = {plan["image"].split("@")[1] for plan in existing.values()}
    images = None
    output.mkdir()
    rejected = 0
    for number, spec in enumerate(specs, 1):
        try:
            if not isinstance(spec, dict) or spec["id"] in seen:
                raise ValueError("invalid draft or duplicate ID")
            if (spec.get("registry", "docker.io") == "docker.io"
                    and str(spec["repository"]).startswith("linuxserver/") and images is None):
                with urlopen(LSIO, timeout=20) as response:
                    images = json.load(response)["data"]["repositories"]["linuxserver"]
            app = draft(spec, images)
            digest = app["image"]["digest"]
            if digest in digests:
                raise ValueError("duplicate image digest")
        except (ValueError, KeyError, OSError, TypeError, AttributeError) as error:
            reason = str(error) if type(error) is ValueError else "check provider data and input fields"
            print(f"Skipped row {number}: {reason}", file=sys.stderr)
            rejected += 1
            continue
        seen.add(app["id"])
        digests.add(digest)
        directory = output / app["id"]
        directory.mkdir()
        with (directory / "manifest.json").open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(app, indent=2, ensure_ascii=False) + "\n")
    print(f"Staged {len(specs)-rejected} drafts, rejected {rejected}")
    return rejected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path, help="new directory for human review")
    args = parser.parse_args()
    try:
        specs = json.loads(args.input.read_text(), object_pairs_hook=unique_keys)
        sys.exit(1 if stage(specs, args.output) else 0)
    except (ValueError, OSError) as error:
        sys.exit(f"Cannot stage drafts: {error}")
