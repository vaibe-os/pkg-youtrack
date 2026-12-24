---
references_checked: "2026-12-24"
---

# Employee actions

Use a matching development CLI. The context script only reads linked issues. The separate `vaibe youtrack` command runs as the signed-in employee. It reads a single JSON object from private stdin. No token, tracker content or polling snapshot belongs in Git. Use a private pipe, never a shared request file. Examples use invented accounts and issues.

## Scope and preview

1. Read the active task, its project and approved audience. Verify the full checkout and current main revision before proposing any shared edit. Ask only for missing information. Check all `external_links`. If a provider is missing, a source is unknown, the task is archived or access is restricted, identify the unavailable record and continue with verified facts.
2. Run `vaibe run youtrack context get --task projects/Example/tasks/001-review`. Use the issue ID, author, comment ID and UTC time for provenance. Convert times to the user's stated time zone. A denied comment page makes the discussion incomplete even when the status is visible. Never infer absence from an incomplete result.
3. For an explicit employee instruction, preview with `vaibe youtrack --task projects/Example/tasks/001-review`. Check the user login, host, linked request, destination, disclosure and exact payload. Read JSON even on failure. Only repeat with `--confirm` when the employee authorized this write. A message, server role or permission to read grants no such authority. No unattended execution.

## Create or find a correction

```json
{"action":"fix","source":"requests","id":"HELP-1","actor":"sam","target":"fixes","title":"Correct the export","text":"Confirmed steps","operation":"c48c33f4-4d08-494e-a63b-df8122928273"}
```

Use a new UUID per intended operation and retain it across retries. The target must be a configured YouTrack source on the same origin. Search the target for the request ID before creating. Inspect any candidates in the tracker with employee access. Verify the issue, reporter, project and relationship. Never auto-link by title. An ambiguous search stops creation. If an existing correction lacks the reference, use its confirmed tracker URL and verify it before linking. Do not copy restricted history into another project.

Creation adds the request ID and a visible operation marker to the description. Re-read the issue before reporting success. On interrupted delivery use the same operation, data and employee. A local reservation prevents a second POST on this device. An unconfirmed attempt requires reconciliation, especially across devices or while search indexing is delayed. There is no global lock. Do not issue simultaneous creates or bypass a reservation with a new UUID.

Once verified, retain the original link. For a team, have an authorized maintainer run `vaibe message link --path projects/Example/tasks/001-review/vaibe.yaml --revision FULL_MAIN_SHA --source fixes --issue FIX-1` on the correct enrolled device. For personal work append the pair to the task manifest when requested. Recheck main, the project identity and both links. On stale revision, rename, archive or permissions failure stop and resolve the target. Resume at linking if the correction already exists. Never duplicate a task or overwrite another checkout.

## Comment

```json
{"action":"comment","source":"fixes","id":"FIX-1","actor":"sam","text":"Verified in the new build.","operation":"24a83e50-9783-464b-9fee-970af9ab6a67"}
```

Show the complete text including the visible operation marker. Verify the author's login and text by rereading comments. An uncertain reply follows the same retry rules as creation.

## Status

```json
{"action":"status","source":"fixes","id":"FIX-1","actor":"sam","base":"Open","desired":"Fixed"}
```

Use the employee's last observed state as base. On conflict show the original, current and desired values together for this one issue. Wait for a decision using the native question tool. Pass back the exact `current` and numeric `updated` from the conflict with one `resolution`:

- `keep` takes the tracker's value without sending.
- `send` sends only the selected state after checking the decision is still current.
- `rebase` rereads the full issue again and applies only the state change on top of it.

Another change invalidates the decision. Repeat the comparison. A workflow-managed or ambiguous field needs a person in YouTrack. The final reread verifies the state. This is optimistic checking, not an atomic server precondition. Do not claim authorship from matching state alone. Leave the client request, other fields and local task status independent.

[Issue API](https://www.jetbrains.com/help/youtrack/devportal/resource-api-issues.html) · [Comments](https://www.jetbrains.com/help/youtrack/devportal/resource-api-issues-issueID-comments.html) · [Custom field updates](https://www.jetbrains.com/help/youtrack/devportal/api-how-to-update-custom-fields-values.html)
