"""Prepare an offline signed Community snapshot or an owner-pinned Custom snapshot."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from catalog import ROOT, catalog, read_recipe, require_supported, verify_registry


def encode(data):
    return base64.b64encode(data).decode("ascii")


def serialize(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode("ascii")


def index(definitions, revision, expires, revoked):
    if not 0 < revision < 2**63 or len(definitions) > 200 or len(revoked) > 200:
        raise ValueError("invalid revision or batch size")
    if any(len(k) > 48 or not re.fullmatch("[a-z][a-z0-9]*(?:-[a-z0-9]+)*", k) for k in revoked):
        raise ValueError("invalid withdrawal ID")
    if set(revoked) & definitions.keys() or len(set(revoked)) != len(revoked):
        raise ValueError("remove revoked recipes and avoid duplicate withdrawals")
    return serialize({"schemaVersion": 1, "revision": revision, "expires": expires,
                      "revoked": sorted(revoked),
                      "definitions": {k: encode(data) for k, data in definitions.items()}})


def sign(payload, key):
    # OpenSSL requires a seekable input for one-shot Ed25519 signatures.
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "payload"
        path.write_bytes(payload)
        signature = subprocess.check_output(["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", str(key), "-in", str(path)])
        public = subprocess.check_output(["openssl", "pkey", "-in", str(key), "-pubout", "-outform", "DER"])
    if len(signature) != 64 or len(public) != 44:
        raise ValueError("expected an Ed25519 key")
    return serialize({"payload": encode(payload), "signature": encode(signature)}), encode(public)


def private_index(paths):
    definitions = {}
    for path in paths:
        app, raw = read_recipe(path)
        require_supported(app)
        key = app["id"]
        if not key.startswith("custom-") or key in definitions:
            raise ValueError("each private recipe needs a distinct custom- ID")
        verify_registry(app["image"])
        definitions[key] = raw
    return index(definitions, 1, 0, [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--custom", nargs="+", type=Path, help="private recipe files")
    source.add_argument("--key", type=Path, help="publisher Ed25519 PEM outside this checkout")
    parser.add_argument("--revision", type=int, help="new positive release number")
    parser.add_argument("--days", type=int, default=30, choices=range(1, 91), metavar="1..90")
    parser.add_argument("--revoke", action="append", default=[], help="withdraw a removed ID")
    parser.add_argument("--output", type=Path, required=True, help="new snapshot file")
    args = parser.parse_args()
    if args.custom:
        if args.revision is not None or args.revoke:
            parser.error("private snapshots are approved by exact digest")
        data = private_index(args.custom)
        settings = {"CUSTOM_FILE": args.output.resolve(), "CUSTOM_SHA256": hashlib.sha256(data).hexdigest()}
    else:
        if not args.revision or args.key.resolve().is_relative_to(ROOT):
            parser.error("provide a release number and keep signing keys outside this repository")
        entries = {}
        catalog(ROOT, online=True, definitions=entries)
        payload = index(entries, args.revision, int(time.time()) + 86400 * args.days, args.revoke)
        data, public = sign(payload, args.key)
        settings = {"COMMUNITY_FILE": args.output.resolve(), "COMMUNITY_KEY": public,
                    "COMMUNITY_REVISION": args.revision}
    if len(data) > 12 * 1024 * 1024:
        raise ValueError("snapshot exceeds the CE size limit")
    with args.output.open("xb") as f:
        f.write(data)
    for name, value in settings.items():
        print(f"AUTARK_CATALOG_{name}={value}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Could not prepare catalog: {error}")
