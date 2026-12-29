# Owner and maintainer guide

This pilot uses local snapshots. You need a CE build with the recipe reader. The default beta does not subscribe to a catalog. There is no web upload, automatic refresh or automatic installation. Changes to service configuration take effect at the next Autark backend start. Review the generated plan and upstream documentation before approving a release or private snapshot.

## Create your own app

Use the virtual environment from the README. Keep private recipes outside this checkout. This example makes a separate, privately maintained copy of IT-Tools.

```sh
mkdir -p "$HOME/my-autark-apps"
python recipe.py --id custom-toolbox --name Toolbox \
  --description "Private browser tools" --port 80 \
  --source https://github.com/CorentinTh/it-tools \
  --setup https://github.com/CorentinTh/it-tools#self-host \
  --repository corentinth/it-tools --version 2024.10.22-7ca5933 \
  --output "$HOME/my-autark-apps/toolbox.json"
python publish.py --custom "$HOME/my-autark-apps/toolbox.json" \
  --output "$HOME/my-autark-apps/owner.snapshot"
```

For another program, use its published Docker Hub namespace, repository, numbered tag, Linux image and documented HTTP container port. The helper looks up the immutable digest. Use `--probe /health` only for a documented path. Repeat `--folder state=/data` with distinct managed names and allowed container paths if the application requires persistent folders. Never put a host path or password in the file. CE currently rejects required environment values, secrets, HTTPS-only services, extra ports, command overrides and multiple containers. An app needing those features requires more work.

For multiple recipes, pass all their JSON paths after `--custom`. Use distinct IDs beginning with `custom-`. Each snapshot is a complete replacement. The tool never overwrites an existing output. To change a recipe, write a new snapshot, inspect the differences and approve its new hash.

Place the snapshot on the server outside app data, readable by Autark and writable only by the administrator. Set the two emitted values in the backend's service environment. Set `AUTARK_CATALOG_CUSTOM_FILE` to the absolute server path. Use `AUTARK_CATALOG_CUSTOM_SHA256` from your own reviewed snapshot. Never accept a private approval hash supplied by someone else. The owner maintains this source.

## Publish Community recipes

Review recipe changes and the rendered plans. Use a trusted checkout of the tooling. Never run publisher code from an unreviewed PR. Keep the Ed25519 private key outside Git, contributor CI and the appliance. Publish the public verification key through a trusted channel independent of the snapshot. For a local rehearsal only, use a temporary key.

```sh
work=$(mktemp -d)
openssl genpkey -algorithm Ed25519 -out "$work/test.pem"
python publish.py --key "$work/test.pem" --revision 1 --days 30 \
  --output "$work/community.snapshot"
```

Keep the private key private. Only the snapshot is a release asset. Use a new positive revision each time, even to refresh the expiry. To revoke an app, remove its recipe first and pass `--revoke app-id` on the replacement release. Include previous withdrawals when relevant and never reuse retired IDs. Send the new revision to owners. Offline appliances learn of withdrawals only when the owner replaces the file or their existing release expires.

Configure the following backend environment values independently of any submitted recipe.

| Variable | Source |
| --- | --- |
| AUTARK_CATALOG_COMMUNITY_FILE | Absolute path to the local signed snapshot, regular file only |
| AUTARK_CATALOG_COMMUNITY_KEY | Trusted publisher's Ed25519 public key, base64 DER SubjectPublicKeyInfo |
| AUTARK_CATALOG_COMMUNITY_REVISION | Exact approved positive release number. Keep the highest approved number and advance it with each update. |

The signature covers the exact payload bytes. The version 1 payload contains a revision, expiry in Unix seconds, withdrawn IDs and a map of IDs to base64 recipe bytes. Each approval binds those bytes to the review. CE rejects wrong keys, wrong revisions and expired releases, then validates each recipe and the host architecture. Custom snapshots use an independent hash and a reserved ID prefix. A recipe cannot replace a bundled app.

## Review in Discover

After the next backend start, open Discover, select the recipe and check the source, image, storage and local port. Accept the permissions to queue it. Changed plans need fresh approval. An invalid source is skipped at startup. Check the backend log and verify the path, revision, expiry and trust settings. Replacing or removing a snapshot at runtime blocks new approvals from its old contents. Restart the backend to reload listings. Removing a listing leaves installed copies and their saved definitions available to My Apps.

The dashboard is local to the server. To view it from a laptop with authorized SSH access, forward the displayed server port to an unused laptop port. For example, if the approved port were 21900, run `ssh -N -L 127.0.0.1:8090:127.0.0.1:21900 user@server` and open `http://127.0.0.1:8090`. Close the tunnel when finished. An app may require further setup. Export container-only data before removal. Managed folders stay on disk without an automatic checkpoint.
