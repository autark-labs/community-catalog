# Contribute a Compose project

Target `development` and add `projects/<id>/` with a stable lowercase ID using letters, numbers and hyphens. Do not reuse a retired ID. The [CE dashboard](https://github.com/autark-labs/autark-os/blob/development/docs/roadmap.md) accepts a reviewed snapshot of this directory. The signed beta catalog still reads version 1 JSON. Use [release operations](OPERATIONS.md) for maintenance, renewals and withdrawals.

## What to supply

- Standard `compose.yaml` describes the project, including services, image references, ports, dependencies and durable volumes.
- Optional `autark.yaml` describes owner inputs and the endpoint. Declare only necessary questions. Give advanced fields safe defaults. Declare secret names and generation policy. Never commit values.
- Use HTTPS for the setup guide. The test channel uses icons already packaged in Core and initials for other projects. Link upstream setup instructions and describe what data persists, what can be reached and what the owner needs to do after deployment.

Use [IT-Tools](projects/it-tools) for a simple web service, [Gogs](projects/gogs) for form inputs and [Homebox](projects/homebox) for a generated secret. Keep each YAML file within 32 KiB. Use `127.0.0.1:${HOST_PORT}:80` with the correct container port for one web service or omit ports for a background service. Bind each form key to a whole environment value such as `TZ: ${ZONE}`. Choose `text`, `number`, `select` or `secret`. Secrets have no default.

Review the actual services, bindings, volumes and variable destinations. Reject privileges, host networking, arbitrary host mounts, Docker sockets, executable setup hooks and silent network exposure. Do not run untrusted submissions in CI. Record the checks performed and any limitations. A community submission requires no app-specific wizard or Core integration.

For an existing release issue include the project ID, release and redacted error. Withdrawals must leave installed copies and owner data intact. Report sensitive issues privately to the maintainers.


## Publish a test snapshot

After reviewing the changes, publish the commit on `development`. From the Community repository, export the complete project directory at the reviewed commit.

```sh
git fetch origin development
git log -1 origin/development
git archive --format=zip -o ../community.zip origin/development projects/
```

Use an immutable commit ID in the archive command when reproducing a specific review. This channel is unsigned. Only use an archive you built from a trusted revision. Include only the two supported YAML filenames under each project. The ZIP limit is 4 MiB and 1,024 entries including directories.

Set the backend environment variable `AUTARK_COMMUNITY_ARCHIVE` to the absolute path of the ZIP and restart the development backend. Check the startup log for the loaded Community count. Find the new listing in Discover, check the form and review its Compose output. Catalog loading never starts containers.

An invalid snapshot leaves the packaged selection in place. The log identifies incompatible projects and explains the errors. Fix them and publish a fresh complete snapshot. To withdraw an app, remove its directory in a new snapshot. Installed projects keep their saved configuration and data. Unset the variable and restart to use the packaged snapshot.
