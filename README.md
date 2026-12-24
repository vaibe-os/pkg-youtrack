# YouTrack integration for vAIbe-OS

[![Latest release](https://img.shields.io/github/v/release/vaibe-os/youtrack)](https://github.com/vaibe-os/youtrack/releases/latest) ![Build not configured](https://img.shields.io/badge/build-not_configured-lightgrey)

This package connects vAIbe-OS projects and workflows to YouTrack. The current release reads linked issues across servers. Each task can have its own links or stay local. The package does not mirror a tracker or synchronize statuses.

In an instance with project-management, install the tagged package from GitHub.

```sh
vaibe package install github.com/vaibe-os/youtrack@v0.1.0
vaibe instance guards
```

For local development, use `vaibe package install <path-to-youtrack>` in a separate instance. Use matching development revisions of CLI, core and project-management for comments and employee actions. Scripts run inside vaibe on demand.

## Link a task

Add a source to `projects/<project>/vaibe.yaml`. Use a separate alias for each remote project and keep other entries.

```yaml
external_sources:
  ops:
    provider: youtrack
    host: https://tracker.example.invalid
    project: OPS
```

Add links to `projects/<project>/tasks/<task>/vaibe.yaml`. Quote IDs. Use the project short name and readable issue ID.

```yaml
external_links:
  - {source: ops, id: "OPS-8"}
```

The project source and task link authorize reading in every clone with the current user's server permissions. Never request an additional confirmation or record per-clone settings.

## Sign in on this device

Run `vaibe run youtrack context login --host https://server.example` in your own terminal. Enter your personal token at the hidden prompt. Use `--replace` for rotation. The CLI keeps one token per server and provider in the private plaintext file `~/.config/vaibe/secrets.yml`. Keep it out of Git and chats. Revoke tokens at the server to disconnect. Existing YouTrack server entries remain usable. GitLab requires a new login.

## Read a task

```sh
vaibe run youtrack context check --task "projects/Example/tasks/001-Example"
vaibe run youtrack context get --task "projects/Example/tasks/001-Example"
```

Check omits issue titles and descriptions. Get returns the linked issue text. Read JSON records even on exit 1. Keep verified results and report individual failures. Empty links make no requests. The client uses HTTPS GET without redirects, with a 2 MiB response limit. Local and remote statuses remain independent.

## Employee actions in development

The development reader also returns comment pages, authors and UTC timestamps per issue. It reports incomplete discussions separately. A signed-in employee can explicitly preview and authorize a targeted write outside the script sandbox. See [employee actions](skills/youtrack-context/references/actions.md) for examples, conflict choices, retry limits and the separate linking step.

## Verify

Run `VAIBE_TEST_PACKAGES=/path/to/workspace go test -count=1 ./internal/app/run/...` from the CLI checkout with both integration packages available. The comparison suites live under `test/legacy`.

[YouTrack issue API](https://www.jetbrains.com/help/youtrack/devportal/operations-api-issues.html)

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
