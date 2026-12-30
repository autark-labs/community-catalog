# Owner and maintainer guide

The controlled beta defaults to bundled apps. Use a CE build with hosted catalog support for automatic refresh, or approve an individual snapshot manually. Neither mode starts apps or updates installed containers automatically.

## Subscribe to signed updates

1. In beta.28 or later, choose **Discover → Community apps → Enable Community**. For beta.27 or centrally managed servers, set `AUTARK_CATALOG_COMMUNITY_ENABLED=true` in the backend service environment and restart the backend. An explicit true or false setting locks the dashboard control. A configured `AUTARK_CATALOG_COMMUNITY_FILE` takes precedence over both.
2. Open Discover and choose **All apps**. Look for the Community source. The header shows the release status and expiry. Review any permission changes in the install plan before approving.
3. The server checks the [latest release asset](https://github.com/autark-labs/community-catalog/releases/latest/download/community.snapshot) on startup and hourly via HTTPS. Core includes the publisher verification key. Each release is a complete signed snapshot. New versions are checked before an atomic cache replacement. Earlier revisions and different content under an existing revision are rejected.
4. If downloading or verifying an update fails, the last trusted copy remains usable until expiry. Expiry blocks new Community installs. A revoked or removed listing disappears when a replacement is applied. Existing apps and their saved definitions stay in My Apps. Custom recipes have separate approval.
5. To stop subscribing, choose **Disable Community**. On a managed server, set the environment flag to false and restart the backend. No installed apps are removed.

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

For another program, use its public Docker Hub or GHCR namespace, repository, numbered tag, Linux image and documented HTTP container port. The helper looks up the immutable digest. Use `--probe /health` only for a documented path. Repeat `--folder state=/data` with distinct managed names and allowed container paths if the application requires persistent folders. Never put a host path or password in the file. CE currently rejects user-supplied environment values and credentials, HTTPS-only services, extra ports, command overrides and multiple containers. An app needing those features requires more work.

An app that accepts a random hexadecimal secret can use `--generate-secret HBOX_AUTH_API_KEY_PEPPER` as in the [Homebox recipe](apps/homebox/manifest.json). Repeat the flag for additional names. The recipe stores only names in `generatedSecrets`. Core generates each value locally on first install. It injects the same value on reinstall. Use a Core build with generated secret support before installing this recipe. Older readers skip definitions with this field.

Privately back up `.autark-secrets.env` beside the app's Compose file along with the mounted folders. Restore the original owner and file mode 0600. Never publish it or expanded Docker output. Changing a name, repository or source URL requires migration. Keep the original secrets when moving data. A new pepper invalidates previously issued API keys.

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

For publication, sign a clean, reviewed commit after its checks pass. Use the authorized release key, never the temporary rehearsal key. Create a GitHub release tagged `catalog-<revision>` at the reviewed commit with the single asset `community.snapshot`. Verify the upload digest before marking the release latest. Download the latest asset and check its digest and acceptance in CE. Renew before the signed expiry. Changing the publisher key requires distributing the replacement verification key to Core independently.

Only the snapshot is a release asset. Use a new positive revision each time, even to refresh the expiry. To revoke an app, remove its recipe first and pass `--revoke app-id` on the replacement release. Include previous withdrawals when relevant and never reuse retired IDs. Offline appliances learn about withdrawals on the next successful refresh. An expired release cannot authorize new installations.

## Pin a local Community snapshot

For a manual deployment, configure the following backend environment values independently of any submitted recipe.

| Variable | Source |
| --- | --- |
| AUTARK_CATALOG_COMMUNITY_FILE | Absolute path to the local signed snapshot, regular file only |
| AUTARK_CATALOG_COMMUNITY_KEY | Trusted publisher's Ed25519 public key, base64 DER SubjectPublicKeyInfo |
| AUTARK_CATALOG_COMMUNITY_REVISION | Exact approved positive release number. Keep the highest approved number and advance it with each update. |

The signature covers the exact payload bytes. The version 1 payload contains a revision, expiry in Unix seconds, withdrawn IDs and a map of IDs to base64 recipe bytes. Each approval binds those bytes to the review. CE rejects wrong keys, wrong revisions and expired releases, then validates each recipe and the host architecture. Custom snapshots use an independent hash and a reserved ID prefix. A recipe cannot replace a bundled app.

## Review in Discover

After the next backend start, open Discover, select the recipe and check the source, image, storage and local port. Accept the permissions to queue it. Changed plans need fresh approval. An invalid manual source is skipped at startup. Check the backend log and verify the path, revision, expiry and trust settings. Replacing or removing a snapshot at runtime blocks new approvals from its old contents. Restart the backend to reload manually selected listings. Removing a listing leaves installed copies and their saved definitions available to My Apps.

Community web apps run on server loopback. In beta.28, **Connection steps** shows the port for your app. To view it from a laptop with authorized SSH access, forward the displayed server port to an unused laptop port. For example, if the approved port were 21900, run `ssh -N -L 127.0.0.1:8090:127.0.0.1:21900 user@server` and open `http://127.0.0.1:8090`. Close the tunnel when finished. An app may require further setup. Export container-only data before removal. Managed folders stay on disk without an automatic checkpoint.

## Provider requirements

These options need Core beta.28 or later. Beta.27 skips recipes that request them. It continues to load compatible entries in the same snapshot.

- **Registry.** Leave `image.registry` absent for Docker Hub. Use `--registry ghcr.io` in the recipe helper to set it to `ghcr.io`. Keep `repository` in `owner/image` form. GHCR requires a public platform index with a numbered tag. The helper checks the digest against the index bytes using an anonymous pull token. No registry credentials or layer downloads are needed.
- **Managed identity.** Use `--managed-user default` for `"settings": ["PUID", "PGID"]` or `--managed-user utc` for `"settings": ["PUID", "PGID", "TZ"]`. Core supplies user and group 1000 and optionally `Etc/UTC`. Confirm the image honors these settings. They do not guarantee that the entire container runs without root privileges.
- **Storage.** A managed identity gives new recipe folders to user and group 1000. Direct access also depends on the parent directory permissions. The app can write to its mounted folders even if the server account cannot browse the app drive. Core blocks reuse of a folder owned by another user. Back up retained data before migrating ownership. Each app has its own folders. The additional container destinations are exactly `/music`, `/books`, `/tv`, `/comics`, `/downloads` and `/attachments`. Choosing the same destination for two apps does not share their data.

## Stage a provider batch

Use `providers.py` for new public recipes. Choose numbered tags and check the publisher and setup instructions first. The default registry is Docker Hub, including Docker Official Images under `library/`. Use `"registry": "ghcr.io"` on a batch row for a public GHCR image. The tool resolves the digest and active Linux platforms for each selected tag. It requires AMD64 for this expansion. Use the single recipe helper for a private recipe or for an update to an existing ID.

Save a JSON list outside the checkout. This illustrates the input shape with example IDs. Replace the sample values with the actual project details.

```json
[
  {
    "id": "example", "name": "Example", "description": "Explain the first visit and storage needs.",
    "repository": "library/example", "version": "1.2.3",
    "source": "https://example.org/project", "setup": "https://example.org/setup",
    "web": {"protocol": "http", "port": 8080}, "folders": [{"name": "state", "target": "/data"}]
  },
  {
    "id": "sample", "name": "Sample", "description": "Explain the first visit and storage needs.",
    "repository": "linuxserver/sample", "version": "1.2.3"
  }
]
```

```sh
work=$(mktemp -d)
python providers.py ../batch.json "$work/drafts"
```

For LinuxServer.io the tool reads the [configuration feed](https://api.linuxserver.io/api/v1/images?include_config=true) and derives the project links, single port and managed folders. Confirm HTTP and the exact tagged version manually against upstream instructions. The feed reflects current configuration. The helper can infer the complete PUID, PGID and TZ set. If a feed omits those names, check the release instructions and request the managed profile explicitly only when documented. Other required inputs, multiple ports and unfamiliar mounts need separate review. For other publishers, supply the documented web port, folders and links yourself.

The output directory must be new and outside `apps/`. Rejections print the row number and give a nonzero exit status. Valid drafts remain available for inspection. Repeated IDs and image digests are skipped. Check against bundled IDs and aliases as well. Review every generated file before copying selected directories into `apps/` and running `python catalog.py --online --plans`. Staging has no signing, publishing or container execution step.
