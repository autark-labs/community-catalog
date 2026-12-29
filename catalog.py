"""Check community data and print review plans. Never pull or run an image."""
import argparse
import json
from pathlib import Path
import sys
from urllib.request import urlopen

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent
SCHEMA = json.loads((ROOT / "manifest.schema.json").read_text())
Draft202012Validator.check_schema(SCHEMA)
VALIDATOR = Draft202012Validator(SCHEMA)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def registry(image):
    url = f"https://hub.docker.com/v2/repositories/{image['repository']}/tags/{image['version']}"
    with urlopen(url, timeout=15) as response:
        metadata = json.load(response)
    if metadata.get("tag_status", "active") != "active":
        raise ValueError("inactive image tag")
    return metadata


def verify_registry(image):
    metadata = registry(image)
    if metadata["digest"] != image["digest"]:
        raise ValueError("tag digest changed, review the new image")
    platforms = {p["architecture"] for p in metadata["images"] if p["os"] == "linux" and p.get("status", "active") == "active"}
    if not set(image["architectures"]) <= platforms:
        raise ValueError("missing declared Linux architecture")


def check_strings(value):
    if isinstance(value, str) and not value.isprintable():
        raise ValueError("unexpected control character")
    if isinstance(value, list):
        for item in value:
            check_strings(item)
    if isinstance(value, dict):
        for item in value.values():
            check_strings(item)


def plan(app):
    if not isinstance(app, dict) or type(app.get("schemaVersion")) is not int or (
            isinstance(app.get("web"), dict) and type(app["web"].get("port")) is not int):
        raise ValueError("schema version and web port must be integers")
    error = next(VALIDATOR.iter_errors(app), None)
    if error:
        # Do not echo a rejected input (it might be a credential).
        raise ValueError(f"{error.json_path}: failed {error.validator} check")
    check_strings(app)
    names, targets = set(), set()
    mounts = []
    for folder in app["folders"]:
        name, target = folder["name"], folder["target"]
        if name in names or any(target == other or target.startswith(other + "/")
                                or other.startswith(target + "/") for other in targets):
            raise ValueError("repeated or overlapping storage")
        names.add(name)
        targets.add(target)
        mounts.append({"managedFolder": name, "containerPath": target})
    if set(app["settings"]) & set(app["secrets"]):
        raise ValueError("setting and secret references must be distinct")
    generated = app.get("generatedSecrets", [])
    if set(generated) & (set(app["settings"]) | set(app["secrets"])):
        raise ValueError("generated names cannot overlap inputs")
    image = app["image"]
    return {
        "id": app["id"], "name": app["name"], "source": app["source"], "setup": app["setup"],
        "support": "Community", "warning": "Use at your own risk",
        "image": f"docker.io/{image['repository']}@{image['digest']}",
        "version": image["version"], "architectures": image["architectures"],
        "web": {**app["web"], "bind": "127.0.0.1", "hostPort": "auto"},
        "privileged": False, "network": "bridge", "mounts": mounts,
        "generatedSecrets": generated,
        "settings": app["settings"], "secretReferences": app["secrets"],
        "probe": app.get("probe"), "retainDataOnRemoval": True,
        "capabilities": dict.fromkeys(["login", "remoteAccess", "backup", "restore", "update"], "unknown"),
    }


def require_supported(app):
    """The wider draft schema can describe capabilities not yet available in CE."""
    preview = plan(app)
    if app["settings"] or app["secrets"] or app["web"]["protocol"] != "http":
        raise ValueError("CE currently requires HTTP and no user-supplied environment or secret inputs")
    if any(f["name"] in {"config", "logs", "compose", "metadata"} for f in app["folders"]):
        raise ValueError("choose a non-reserved managed folder name")
    return preview


def read_recipe(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 32768:
        raise ValueError("expected a small regular recipe file")
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys), raw


def catalog(root, online=False, *, definitions=None):
    apps = root / "apps"
    if apps.is_symlink() or not apps.is_dir():
        raise ValueError("expected apps directory")
    plans = {}
    for directory in sorted(apps.iterdir()):
        path = directory / "manifest.json"
        if (directory.is_symlink() or not directory.is_dir() or path.is_symlink()
                or not path.is_file() or list(directory.iterdir()) != [path]
                or path.stat().st_size > 32_768):
            raise ValueError("each app needs one small regular manifest.json")
        app, raw = read_recipe(path)
        preview = require_supported(app)
        if app["id"].startswith("custom-"):
            raise ValueError("custom- is reserved for private recipes")
        if app["id"] != directory.name or app["id"] in plans:
            raise ValueError("app ID must be unique and match its directory")
        if online:
            verify_registry(app["image"])
        plans[app["id"]] = preview
        if definitions is not None:
            definitions[app["id"]] = raw
    return plans


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="compare tags and architectures with Docker Hub")
    parser.add_argument("--preview", metavar="ID", help="print a single review plan")
    parser.add_argument("--plans", action="store_true", help="print every review plan")
    args = parser.parse_args()
    try:
        entries = catalog(ROOT, args.online)
        if args.plans:
            print(json.dumps(entries, indent=2))
        elif args.preview:
            print(json.dumps(entries[args.preview], indent=2))
        else:
            print(f"Checked {len(entries)} community definitions")
    except (ValueError, KeyError, OSError, RecursionError) as error:
        sys.exit(f"Catalog check failed: {error}")
