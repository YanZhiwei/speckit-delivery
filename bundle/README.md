# Spec Kit Delivery Bundle

Installs the official Spec Kit `bug` extension, the Spec Kit Delivery extensions,
and the standalone read-only Performance Audit workflow. Run official Spec Kit
commands directly for delivery. The `speckit.delivery.route` and `sd`
compatibility entries help you find commands and run explicit Delivery utilities.

Before release installation, add the versioned Extension and Workflow catalogs documented in the repository README. The bundle intentionally declares no integration and inherits the integration initialized in the target project.

## Installed workflows

- `performance-audit`: optional read-only measurement of CI, Actions, SD, and Delivery latency.

The bundle does not create a remote repository, publish a PR, or execute project-specific build commands without the target project's configuration and authorization. Tests, hooks, CI, and PR/MR remain project-owned; normal delivery requires no custom review report or ready-for-PR artifact.
