# Autark community projects

CE development follows the [Compose project plan](https://github.com/autark-labs/autark-os/blob/development/docs/roadmap.md). Use a standard `compose.yaml` for services and an optional `autark.yaml` for questions. Contributors own the project settings. Autark owns validation, generic forms and lifecycle. See [contributing](CONTRIBUTING.md).

## Compose test channel

The `development` branch publishes [Compose projects](projects/) for the development build of Autark-OS. Start with the [contribution and publishing steps](CONTRIBUTING.md). No Core changes are needed for a new project that fits the existing contract.

## Released catalog · revision 4

The following is an operational reference for existing beta users. The signed beta publisher consumes only version 1 JSON. Its release process is separate from the Compose test channel. Changes here do not automatically update installed servers.

**Community · Use at your own risk.** A signature identifies a release publisher. It cannot prove that an image is safe or that login, startup, remote access, updates or recovery work. Keep independent backups. No recipe here is Autark Verified.

## Use the published catalog

On [Autark-OS beta.29](https://github.com/autark-labs/autark-os/releases/tag/v0.9.1-beta.29), open **Discover → Community apps → Enable Community**. Filter by category, image publisher or source. Choose **Connection steps** for a server-only app when browsing remotely. See the [setup guide](https://github.com/autark-labs/autark-os/blob/main/docs/first-run.md#try-community-apps) and [update and offline behavior](OPERATIONS.md#subscribe-to-signed-updates). Nothing installs automatically.

## Browse the 62 recipes in revision 4

For first-use instructions, open a recipe and follow its setup link. All 62 images list Linux AMD64 and ARM64 builds. Twenty-nine recipes request managed storage. Files outside managed folders can disappear when a container is replaced. Keep browser desktops private, since access to the web port can give someone control of the entire session.

| Use | Recipes |
| --- | --- |
| Household and personal records | [Homebox](apps/homebox/manifest.json), [HomeLists](apps/homelists/manifest.json), [Exercise Diary](apps/exercise-diary/manifest.json), [ClickAHabit](apps/clickahabit/manifest.json), [ReDiary](apps/rediary/manifest.json), [InFlower](apps/inflower/manifest.json), [WatchYourNuts](apps/watch-your-nuts/manifest.json) |
| Dashboards and monitoring | [Dashy](apps/dashy/manifest.json), [Homer](apps/homer/manifest.json), [MiniBoard](apps/miniboard/manifest.json), [SmokePing](apps/smokeping/manifest.json), [LightAlert](apps/lightalert/manifest.json), [InfluxDB](apps/influxdb/manifest.json), [Prometheus Pushgateway](apps/pushgateway/manifest.json), [OpenSpeedTest](apps/openspeedtest/manifest.json) |
| Documents and collaboration | [BentoPDF](apps/bentopdf/manifest.json), [draw.io](apps/drawio/manifest.json), [Doocs MD](apps/doocs-md/manifest.json), [Etherpad](apps/etherpad/manifest.json), [WBO](apps/wbo/manifest.json), [Raneto](apps/raneto/manifest.json), [LibreTranslate](apps/libretranslate/manifest.json), [FileCodeBox](apps/filecodebox/manifest.json) |
| Feeds, search and media | [RSSHub](apps/rsshub/manifest.json), [RSS-Bridge](apps/rss-bridge/manifest.json), [SearXNG](apps/searxng/manifest.json), [go-LinkSaver](apps/linksaver/manifest.json), [SyncLounge](apps/synclounge/manifest.json), [VLC](apps/vlc/manifest.json) |
| Web clients and communication | [Firefox](apps/firefox/manifest.json), [FileZilla](apps/filezilla/manifest.json), [FluffyChat](apps/fluffychat/manifest.json), [Thunderbird](apps/thunderbird/manifest.json), [Shlink Web Client](apps/shlink-web-client/manifest.json) |
| Development and data | [Adminer](apps/adminer/manifest.json), [Pgweb](apps/pgweb/manifest.json), [Gogs](apps/gogs/manifest.json), [Docker Registry UI](apps/registry-ui/manifest.json), [Mailpit](apps/mailpit/manifest.json), [Swagger Editor](apps/swagger-editor/manifest.json), [Swagger UI](apps/swagger-ui/manifest.json), [Gotenberg](apps/gotenberg/manifest.json), [PlantUML Server](apps/plantuml/manifest.json), [Kroki](apps/kroki/manifest.json) |
| Browser and HTTP tools | [IT-Tools](apps/it-tools/manifest.json), [OmniTools](apps/omni-tools/manifest.json), [CyberChef](apps/cyberchef/manifest.json), [go-httpbin](apps/httpbin/manifest.json), [Whoami](apps/whoami/manifest.json), [Who-Dat](apps/who-dat/manifest.json) |

## Additional recipes for beta.28

The following 12 recipes require [provider support](OPERATIONS.md#provider-requirements). Beta.27 continues to show the original 50. Apps cannot access other apps’ media folders through these recipes.

| Use | Recipes |
| --- | --- |
| Music, books and TV | [mStream](apps/mstream/manifest.json), [Lidarr](apps/lidarr/manifest.json), [LazyLibrarian](apps/lazylibrarian/manifest.json), [Mylar3](apps/mylar3/manifest.json), [Medusa](apps/medusa/manifest.json), [SickGear](apps/sickgear/manifest.json) |
| Requests and indexers | [Ombi](apps/ombi/manifest.json), [NZBHydra 2](apps/nzbhydra2/manifest.json) |
| Notifications and sharing | [Apprise API](apps/apprise-api/manifest.json), [PairDrop](apps/pairdrop/manifest.json) |
| GitHub Container Registry | [drawDB](apps/drawdb/manifest.json), [ConvertX](apps/convertx/manifest.json) |

ConvertX uses a generated signing secret. Back up its hidden `.autark-secrets.env` and the managed files folder together. drawDB keeps edits in your browser. Export diagrams to retain a copy.

## First-use examples

| Recipe | First use | Host considerations |
| --- | --- | --- |
| [Homebox](apps/homebox/manifest.json) | Register an account and inventory household items | Registration is open by default. Keep the app private and back up the managed inventory folder. |
| [IT-Tools](apps/it-tools/manifest.json) | Format text or convert data in a browser | Avoid pasting sensitive data into an untrusted deployment. |
| [Adminer](apps/adminer/manifest.json) | Connect to an existing database | Bring reachable database details and credentials at login. No database is installed. |
| [draw.io](apps/drawio/manifest.json) | Create a diagram and save it to your device | No server document storage is configured. |
| [OpenSpeedTest](apps/openspeedtest/manifest.json) | Measure the path from your browser to the app | A tunnel or proxy changes the result. Tests can saturate the link. |

Homebox uses a managed inventory folder at `/data`. Starting with [revision 2](https://github.com/autark-labs/community-catalog/releases/tag/catalog-2), Core generates and retains its API key pepper. Back up the hidden `.autark-secrets.env` file beside Compose along with the inventory. Preserve any existing pepper when migrating a manual installation. Replacing it invalidates existing API keys.

The Debian 12 AMD64 pilot confirmed that Homebox 0.27.1 retained an inventory item and a working API key across restart, removal with data retained, reinstall and a cold VM boot. Recovery from backup and ARM64 runtime behavior remain untested. The other four examples in the table declare no persistent mounts.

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

The online check compares tags, digests and Linux architectures with Docker Hub and the GitHub Container Registry. CI runs that check and prints all review plans. None of these commands pull or execute images. Core chooses an available host port and binds the dashboard to loopback. Use the approved port when connecting through a server tunnel.

- [Create a private app or publish a signed release](OPERATIONS.md)
- [Contribute a Compose project](CONTRIBUTING.md)
- [Version 1 schema](manifest.schema.json) and [tested rejection cases](tests/test_catalog.py)

Report recipe issues here with the app ID, version and redacted error. For setup and app behavior use the upstream links in the recipe. Report Autark installation defects to Core. For sensitive issues follow [Autark's private reporting guidance](https://github.com/autark-labs/autark-os/blob/main/SECURITY.md).
