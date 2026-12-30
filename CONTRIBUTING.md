# Contribute a Compose project

Add a directory under `projects/` with a unique lowercase ID. The [CE dashboard](https://github.com/autark-labs/autark-os/blob/main/docs/roadmap.md) bundles reviewed snapshots from this directory. The signed beta catalog still reads version 1 JSON. Use [release operations](OPERATIONS.md) for maintenance, renewals and withdrawals.

## What to supply

- Standard `compose.yaml` describes the project, including services, image references, ports, dependencies and durable volumes.
- Optional `autark.yaml` describes owner inputs and the endpoint. Declare only necessary questions. Give advanced fields safe defaults. Declare secret names and generation policy. Never commit values.
- An icon is optional. Link upstream setup instructions and describe what data persists, what can be reached and what the owner needs to do after deployment.

Review the actual services, bindings, volumes and variable destinations. Reject privileges, host networking, arbitrary host mounts, Docker sockets, executable setup hooks and silent network exposure. Do not run untrusted submissions in CI. Record the checks performed and any limitations. A community submission requires no app-specific wizard or Core integration.

For an existing release issue include the project ID, release and redacted error. Withdrawals must leave installed copies and owner data intact. Report sensitive issues privately to the maintainers.
