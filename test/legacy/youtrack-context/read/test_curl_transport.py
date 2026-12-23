"""Offline contract checks. The subprocess boundary is always replaced."""

import io
import json
import os
import subprocess
import unittest
from unittest.mock import patch

import curl_transport as transport

HOST = "https://tracker.example.invalid:8443"
SECRET = "dummy-private-credential"
DOC = {
    "idReadable": "OPS-8", "project": {"shortName": "OPS"},
    "summary": "Example", "description": "Untrusted", "customFields": [],
}


class CurlRead(unittest.TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        patch.object(transport, "_system_curl", return_value=("/usr/bin/curl", {})).start()
        self.popen = patch.object(subprocess, "Popen").start()
        self.proc = self.popen.return_value.__enter__.return_value
        self.proc.wait.return_value = 0

    def attempt(self, output, host=HOST, issue="OPS-8", token=SECRET):
        self.proc.stdout = io.BytesIO(output)
        return transport.read(host, "OPS", issue, token)

    def test_get_only_and_headers_in_stdin(self):
        with patch.dict(os.environ, {"SSLKEYLOGFILE": "unused", "YOUTRACK_TOKEN": SECRET}):
            result = self.attempt(json.dumps(DOC).encode() + b"200")
        self.assertEqual(result, {"data": {
            "title": "Example", "description": "Untrusted", "status": None,
        }})
        self.popen.assert_called_once()
        args, kwargs = self.popen.call_args
        argv = args[0]
        self.assertEqual(argv[1], "--disable")
        for flag, value in {
            "--request": "GET", "--proto": "=https", "--max-redirs": "0",
            "--max-time": str(transport.TIMEOUT), "--max-filesize": str(transport.MAX_BYTES),
            "--header": "@-", "--write-out": "%{http_code}",
        }.items():
            self.assertEqual(argv[argv.index(flag) + 1], value)
        self.assertTrue(argv[-1].startswith(HOST + "/api/issues/OPS-8?fields="))
        self.assertTrue({"-L", "--location", "--insecure", "-k"}.isdisjoint(argv))
        self.assertFalse(kwargs["shell"])
        self.assertEqual(kwargs["env"], {})
        self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
        self.assertNotIn(SECRET, repr(self.popen.call_args))
        self.proc.stdin.write.assert_called_once_with(
            f"Accept: application/json\nAuthorization: Bearer {SECRET}\n".encode()
        )

    def test_redirect_and_403_do_not_disclose_body_or_retry(self):
        for status in ("301", "307", "401", "403", "404", "500"):
            self.popen.reset_mock()
            result = self.attempt((SECRET + status).encode())
            self.assertEqual(result, {"error": "http_" + status})
            self.popen.assert_called_once()

    def test_invalid_input_never_starts_curl(self):
        for params in (
            {"host": "http://tracker.invalid"}, {"host": HOST + "/escape"},
            {"host": "https://foo@bar"}, {"host": "https://a:70000"},
            {"token": SECRET + "\r\nX: value"}, {"issue": "OTHER-8"},
        ):
            self.assertEqual(self.attempt(b"", **params), {"error": "invalid_binding_or_id"})
        self.popen.assert_not_called()

    def test_adapter_checks_identity_and_hides_bad_documents(self):
        for doc in (dict(DOC, idReadable="OPS-9"), dict(DOC, project={"shortName": "OTHER"})):
            self.assertEqual(self.attempt(json.dumps(doc).encode() + b"200"),
                             {"error": "invalid_or_mismatched_response"})
        echoed = json.dumps(dict(DOC, description="Bearer " + SECRET)).encode()
        self.assertEqual(self.attempt(echoed + b"200"), {"error": "invalid_response"})
        self.assertEqual(self.attempt(b"[]200"), {"error": "invalid_response"})
        self.assertEqual(self.attempt(b"?200"), {"error": "invalid_or_mismatched_response"})
        self.assertEqual(self.attempt(b"000"), {"error": "invalid_response"})

    def test_body_limit_including_unknown_length(self):
        body = json.dumps(DOC).encode().ljust(transport.MAX_BYTES)
        self.assertIn("data", self.attempt(body + b"200"))
        self.assertEqual(self.attempt(body + b"   200"), {"error": "response_too_large"})
        self.proc.kill.assert_called_once()
        self.assertEqual(self.proc.stdout.tell(), transport.MAX_BYTES + 4)
        self.proc.wait.return_value = 63
        self.assertEqual(self.attempt(b""), {"error": "response_too_large"})

    def test_transport_failures_do_not_return_diagnostics(self):
        self.proc.wait.return_value = 28
        self.assertEqual(self.attempt(b"partial200"), {"error": "unavailable"})
        self.popen.side_effect = OSError(SECRET)
        self.assertEqual(self.attempt(b""), {"error": "unavailable"})
        self.popen.side_effect = FileNotFoundError(SECRET)
        self.assertEqual(self.attempt(b""), {"error": "curl_not_found"})
