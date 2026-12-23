"""Read a single issue from the configured HTTPS origin using system curl."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from threading import Timer
from urllib.parse import urlsplit

import adapter

MAX_BYTES = 2 * 1024 * 1024
TIMEOUT = 10


def _system_curl():
    # Never resolve an executable from a checkout or its virtual environment.
    if os.name == "nt":
        root = os.environ.get("SystemRoot", r"C:\Windows")
        return str(Path(root) / "System32" / "curl.exe"), {"SystemRoot": root}
    return shutil.which("curl", path=os.defpath), {}


def _transfer(url, headers):
    executable, env = _system_curl()
    if not executable:
        raise FileNotFoundError
    args = [
        executable, "--disable", "--silent", "--globoff", "--proto", "=https",
        "--request", "GET", "--max-redirs", "0", "--max-time", str(TIMEOUT),
        "--max-filesize", str(MAX_BYTES), "--header", "@-",
        "--write-out", "%{http_code}", "--url", url,
    ]
    with subprocess.Popen(
        args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        cwd=Path(executable).parent, env=env, shell=False,
    ) as proc:
        watchdog = Timer(TIMEOUT + 2, proc.kill)
        watchdog.start()
        try:
            with proc.stdin:
                proc.stdin.write(headers)
            # Older curl cannot enforce --max-filesize for unknown-length bodies.
            # The final three bytes are the HTTP status, only on a successful run.
            output = proc.stdout.read(MAX_BYTES + 4)
            if len(output) > MAX_BYTES + 3:
                proc.kill()
                return 63, b""
            return proc.wait(), output
        finally:
            watchdog.cancel()


def read(host: str, project: str, issue: str, token: str) -> dict:
    """Keep the secret in a pipe, suppress diagnostics and reject redirects."""
    try:
        if not isinstance(host, str) or not re.fullmatch(
            r"https://[A-Za-z0-9][A-Za-z0-9.-]*(?::[0-9]{1,5})?", host
        ) or urlsplit(host).port == 0:
            return {"error": "invalid_binding_or_id"}
        path, headers = adapter.build_request(project, issue, token)
    except ValueError:
        return {"error": "invalid_binding_or_id"}
    request = "".join(f"{key}: {value}\n" for key, value in headers.items()).encode("ascii")
    try:
        code, output = _transfer(host + path, request)
    except FileNotFoundError:
        return {"error": "curl_not_found"}
    except (OSError, subprocess.SubprocessError):
        return {"error": "unavailable"}
    if code == 63:
        return {"error": "response_too_large"}
    if code:
        return {"error": "unavailable"}
    body, status = output[:-3], output[-3:]
    if not re.fullmatch(rb"[1-5][0-9]{2}", status):
        return {"error": "invalid_response"}
    if status != b"200":
        return {"error": "http_" + status.decode("ascii")}
    try:
        document = json.loads(body)
        if not isinstance(document, dict):
            return {"error": "invalid_response"}
        data = adapter.parse_issue(project, issue, document)
    except (ValueError, RecursionError, OverflowError):
        return {"error": "invalid_or_mismatched_response"}
    if any(token in value for value in data.values() if value is not None):
        return {"error": "invalid_response"}
    return {"data": data}
