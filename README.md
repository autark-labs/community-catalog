# Autark community catalog

Choose a recipe for a homelab app, propose one for everyone, or keep a Custom recipe on your own server. A recipe describes a single HTTP container. It cannot supply a command, Docker Compose file, host path, secret or public binding. Autark CE reviews the plan locally and asks the owner before queueing an install.

**Community · Use at your own risk.** A signature identifies a release publisher. It cannot prove that an image is safe or that login, startup, remote access, updates or recovery work. Keep independent backups. No recipe here is Autark Verified.

## Use the published catalog

Use [Autark-OS beta.27 or newer](https://github.com/autark-labs/autark-os/releases/tag/v0.9.1-beta.27) for all five recipes. Follow the [setup guide](https://github.com/autark-labs/autark-os/blob/main/docs/first-run.md#try-community-apps) or set `AUTARK_CATALOG_COMMUNITY_ENABLED=true` in the backend service environment and restart the backend. Discover checks the [latest signed release](https://github.com/autark-labs/community-catalog/releases/latest) in the background. Select **All apps** and look for Community recipes. Nothing installs automatically. See [update and offline behavior](OPERATIONS.md#subscribe-to-signed-updates).

## First recipes

| Recipe | First use | Host considerations |
| --- | --- | --- |
| [Homebox](apps/homebox/manifest.json) | Register an account and inventory household items | Registration is open by default. Keep the app private and back up the managed inventory folder. |
| [IT-Tools](apps/it-tools/manifest.json) | Format text or convert data in a browser | Avoid pasting sensitive data into an untrusted deployment. |
| [Adminer](apps/adminer/manifest.json) | Connect to an existing database | Bring reachable database details and credentials at login. No database is installed. |
| [draw.io](apps/drawio/manifest.json) | Create a diagram and save it to your device | No server document storage is configured. |
| [OpenSpeedTest](apps/openspeedtest/manifest.json) | Measure the path from your browser to the app | A tunnel or proxy changes the result. Tests can saturate the link. |

Homebox uses a managed inventory folder at `/data`. Starting with [revision 2](https://github.com/autark-labs/community-catalog/releases/tag/catalog-2), Core generates and retains its API key pepper. Back up the hidden `.autark-secrets.env` file beside Compose along with the inventory. Preserve any existing pepper when migrating a manual installation. Replacing it invalidates existing API keys.

All five recipes target Linux AMD64 and ARM64. The Debian 12 AMD64 pilot confirmed that Homebox 0.27.1 retained an inventory item and a working API key across restart, removal with data retained, reinstall and a cold VM boot. Recovery from backup and ARM64 runtime behavior remain untested. The other four recipes declare no persistent mounts.

## Try the example

Use Python 3.10 or newer and OpenSSL 3. Work in a virtual environment.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python catalog.py
python catalog.py --online --preview it-tools
```

The online check compares tags, digests and Linux architectures with Docker Hub. CI runs that check and prints all review plans. None of these commands pull or execute images. Core chooses an available host port and binds the dashboard to loopback. Use the approved port when connecting through a server tunnel.

- [Create a private app or publish a signed release](OPERATIONS.md)
- [Contribute and maintain a recipe](CONTRIBUTING.md)
- [Version 1 schema](manifest.schema.json) and [tested rejection cases](tests/test_catalog.py)

Report recipe issues here with the app ID, version and redacted error. For setup and app behavior use the upstream links in the recipe. Report Autark installation defects to Core. For sensitive issues follow [Autark's private reporting guidance](https://github.com/autark-labs/autark-os/blob/main/SECURITY.md).
