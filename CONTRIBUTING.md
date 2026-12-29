# Add a Community app

1. Use [the recipe helper](OPERATIONS.md#create-your-own-app) with a public ID or copy [the example](apps/it-tools/manifest.json) to
   `apps/<stable-id>/manifest.json`. Use a lowercase, hyphenated ID that
   matches the directory. The custom- prefix is reserved for owner recipes. Include only this file for an app.
2. Give the app a name, short description, upstream source and upstream setup
   link. Add a public maintainer handle if you are available to help.
3. Choose a public upstream Docker Hub or GHCR repository and a versioned tag. Record
   its exact index digest and only the Linux architectures it provides.
   For the example, inspect [the release metadata](https://hub.docker.com/v2/repositories/corentinth/it-tools/tags/2024.10.22-7ca5933).
   Confirm upstream authorship independently. A digest alone cannot establish it.
4. Specify one HTTP container port. A probe is an optional path on
   that same app. Describe persistent folders by managed name and container
   target, for example `{"name":"library","target":"/data"}`. Keep `secrets` empty. Use
   `settings: []` unless the app supports the [managed user and timezone](OPERATIONS.md#provider-requirements).
   Review all requested folders, including optional ones. HTTPS-only apps, arbitrary
   environment values and additional ports remain unsupported. Never submit
   credentials, private addresses, host paths or local configuration.
   For random app secrets, use the optional `generatedSecrets` list with up to
   eight distinct names matching `[A-Z][A-Z0-9_]*_(SECRET|KEY|PEPPER|TOKEN|PASSWORD)`
   and at most 64 characters each. Confirm that the app accepts 96 lowercase
   hex characters. See [Homebox](apps/homebox/manifest.json). Never put a value
   or a path in this list.
5. Run the [checks](README.md#try-the-example) with your ID. In the pull
   request, link upstream instructions, explain storage, first use and
   limitations, and list any tests you ran. Startup evidence is welcome.
   No custom login integration, recovery drill or Core patch is required.

For multiple new apps, [stage a provider batch](OPERATIONS.md#stage-a-provider-batch) in a separate directory and review each draft individually.

## Review and maintenance

Reviewers compare the rendered plan with upstream documentation, including
image ownership, protocols, storage and changes to permissions. Reject
privileged mode, raw Compose, scripts, devices, host networking, socket mounts,
public bindings and embedded credentials. See [rejected examples](tests/test_catalog.py).
The checker handles structural rules. Human review covers provenance,
misleading descriptions and the suitability of the application.

Contributors can propose version changes in a new PR with the updated digest,
architecture list, migration risks and any permission changes. Prefer one
app per PR. Keep validation and workflow changes separate from app submissions.
No PR should need a production credential, access to a Docker daemon or
execution of submitted images.

For a broken definition, report its ID, version and redacted error here.
Send application questions upstream. Report platform failures to Autark.
For withdrawal, remove the app directory in a PR, request a new [signed release](OPERATIONS.md#publish-community-recipes) and record the reason,
affected versions and safe alternatives. Never repurpose the ID. A delisting
must leave installed copies and owner data intact. Report sensitive issues
privately to Autark maintainers before publishing technical details.
