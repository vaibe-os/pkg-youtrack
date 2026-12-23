"""Build and validate one YouTrack issue read. The caller pins the origin."""

import re
from urllib.parse import urlsplit

PROVIDER = "youtrack"
_FIELDS = "idReadable,summary,description,project(shortName),customFields($type,name,value(name))"


def origin(host):
    if not isinstance(host, str) or not re.fullmatch(
        r"https://[A-Za-z0-9][A-Za-z0-9.-]*(?::[0-9]{1,5})?", host
    ):
        raise ValueError("expected HTTPS origin")
    url = urlsplit(host)
    if not url.hostname or url.port == 0:
        raise ValueError("invalid origin")
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
           for label in url.hostname.split(".")):
        raise ValueError("invalid hostname")
    return url.hostname, url.port or 443


def _validate_target(project: str, issue: str) -> None:
    if (
        not isinstance(project, str)
        or not re.fullmatch(r"[A-Za-z0-9]+(?:[_-][A-Za-z0-9]+)*", project)
        or not re.search(r"[A-Za-z]", project)
        or not isinstance(issue, str)
        or not re.fullmatch(re.escape(project) + r"-[1-9][0-9]*", issue)
    ):
        raise ValueError("Invalid YouTrack target")


def build_request(project: str, issue: str, token: str) -> tuple[str, dict[str, str]]:
    """Return a relative GET target and headers for a permanent token."""
    _validate_target(project, issue)
    if not isinstance(token, str) or not re.fullmatch(r"[!-~]+", token):
        raise ValueError("Invalid YouTrack token")
    return f"/api/issues/{issue}?fields={_FIELDS}", {
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }


def _text(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Invalid YouTrack text")
    return value


def _status(fields: object) -> str | None:
    if not isinstance(fields, list):
        raise ValueError("Invalid YouTrack custom fields")
    states = []
    for field in fields:
        if not isinstance(field, dict) or "value" not in field:
            raise ValueError("Invalid YouTrack field")
        kind = _text(field.get("$type"))
        _text(field.get("name"))
        if kind not in ("StateIssueCustomField", "StateMachineIssueCustomField"):
            continue
        value = field["value"]
        if value is None:
            if kind == "StateIssueCustomField":
                states.append(None)
            continue
        if not isinstance(value, dict):
            raise ValueError("Invalid YouTrack state")
        # A workflow can manage other types too, including users and enums.
        if kind == "StateMachineIssueCustomField" and value.get("$type") != "StateBundleElement":
            continue
        states.append(_text(value.get("name")))
    # Several state fields can track independent processes in one project.
    return states[0] if len(states) == 1 else None


def parse_issue(project: str, issue: str, body: dict) -> dict:
    """Verify both identifiers before returning untrusted issue text."""
    _validate_target(project, issue)
    if (
        not isinstance(body, dict)
        or body.get("idReadable") != issue
        or not isinstance(body.get("project"), dict)
        or body["project"].get("shortName") != project
    ):
        raise ValueError("Unexpected YouTrack issue")
    if "description" not in body or not isinstance(body["description"], (str, type(None))):
        raise ValueError("Invalid YouTrack description")
    return {
        "title": _text(body.get("summary")),
        "description": body["description"] or "",
        "status": _status(body.get("customFields")),
    }
