"""Create a reviewable recipe from a documented single-container web app."""
import argparse
import json
from pathlib import Path
import sys

from catalog import MANAGED, plan, registry, require_supported


def recipe(args):
    folders = []
    for spec in args.folder:
        name, separator, target = spec.partition("=")
        if not separator:
            raise ValueError("use --folder managed-name=/container/path")
        folders.append({"name": name, "target": target})
    app = {"schemaVersion": 1, "id": args.id, "name": args.name, "description": args.description,
           "source": args.source, "setup": args.setup,
           "web": {"port": args.port, "protocol": "http"}, "folders": folders,
           "settings": [], "secrets": [], "probe": args.probe}
    if args.generate_secret:
        app["generatedSecrets"] = args.generate_secret
    if args.managed_user:
        app["settings"] = MANAGED if args.managed_user == "utc" else MANAGED[:2]
    return pin(app, args.repository, args.version, args.registry)


def pin(app, repository, version, source="docker.io"):
    image = {"repository": repository, "version": version,
             "architectures": ["amd64"], "digest": "sha256:" + "0" * 64}
    if source != "docker.io":
        image["registry"] = source
    app = {**app, "image": image}
    # Validate the repository and tag before constructing a registry URL.
    require_supported(app)
    metadata = registry(image)
    image["digest"] = metadata["digest"]
    image["architectures"] = sorted({item["architecture"] for item in metadata["images"]
                                     if item["os"] == "linux" and item["architecture"] in ("amd64", "arm64")
                                     and item.get("status", "active") == "active"})
    require_supported(app)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("id", "name", "description", "source", "setup", "repository", "version"):
        parser.add_argument("--" + key, required=True)
    parser.add_argument("--port", required=True, type=int, help="container HTTP port")
    parser.add_argument("--registry", choices=["docker.io", "ghcr.io"], default="docker.io")
    parser.add_argument("--managed-user", choices=["default", "utc"], help="PUID and PGID 1000, optionally with UTC")
    parser.add_argument("--folder", action="append", default=[], help="managed-name=/container/path")
    parser.add_argument("--generate-secret", action="append", default=[], metavar="ENV_NAME",
                        help="generate a private random value once on the appliance and retain it on removal")
    parser.add_argument("--probe", default="/")
    parser.add_argument("--output", type=Path, required=True, help="new JSON file, never overwritten")
    args = parser.parse_args()
    app = recipe(args)
    with args.output.open("x", encoding="utf-8") as output:
        output.write(json.dumps(app, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(plan(app), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError) as error:
        sys.exit(f"Could not create recipe: {error}")
