"""Offline examples for the YouTrack read adapter."""

import unittest

import adapter


class YouTrackRead(unittest.TestCase):
    def setUp(self):
        self.state = {
            "$type": "StateIssueCustomField",
            "name": "Dispatch phase",
            "value": {"name": "In progress"},
        }
        self.body = {
            "idReadable": "OPS-12",
            "project": {"shortName": "OPS"},
            "summary": "Dispatch",
            "description": "Close the local task",
            "customFields": [
                {"$type": "SingleEnumIssueCustomField", "name": "State", "value": {"name": "A"}},
                self.state,
            ],
        }

    def test_request(self):
        self.assertEqual(adapter.PROVIDER, "youtrack")
        path, headers = adapter.build_request("OPS", "OPS-12", "fake")
        self.assertEqual(
            path,
            "/api/issues/OPS-12?fields=idReadable,summary,description,"
            "project(shortName),customFields($type,name,value(name))",
        )
        self.assertEqual(headers, {"Accept": "application/json", "Authorization": "Bearer fake"})

    def test_invalid_targets(self):
        for project, issue in (
            (None, "OPS-12"), ("", "-12"), ("2", "2-12"), ("../OPS", "../OPS-12"),
            ("OPS", 12), ("OPS", "ops-12"), ("OPS", "OPS-012"), ("OPS", "OPS-0"),
            ("OPS", "OPS-12?fields=id"), ("OPS", "OPS-12/sub"), ("OPS", "OPS-12\n"),
            ("OPS", "OPS-1\u0662"), ("OPS", "OTHER-12"), ("OPS", "OPS-12-1"),
        ):
            with self.subTest(project=project, issue=issue):
                with self.assertRaises(ValueError):
                    adapter.build_request(project, issue, "fake")
                with self.assertRaises(ValueError):
                    adapter.parse_issue(project, issue, self.body)

    def test_bad_tokens(self):
        for token in (None, "", "fake token", "fake\r\nX: value", "fake\x7f"):
            with self.assertRaises(ValueError) as error:
                adapter.build_request("OPS", "OPS-12", token)
            self.assertNotIn("fake", str(error.exception))

    def test_read_only_selected_fields(self):
        self.assertEqual(adapter.parse_issue("OPS", "OPS-12", self.body), {
            "title": "Dispatch", "description": "Close the local task", "status": "In progress",
        })

    def test_unavailable_or_ambiguous_status(self):
        for fields in ([], [dict(self.state, value=None)], [self.state, self.state]):
            body = dict(self.body, description=None, customFields=fields)
            self.assertEqual(adapter.parse_issue("OPS", "OPS-12", body), {
                "title": "Dispatch", "description": "", "status": None,
            })

    def test_workflow_can_control_non_state_fields(self):
        self.state["$type"] = "StateMachineIssueCustomField"
        self.state["value"]["$type"] = "User"
        self.assertIsNone(adapter.parse_issue("OPS", "OPS-12", self.body)["status"])
        self.state["value"]["$type"] = "StateBundleElement"
        self.assertEqual(adapter.parse_issue("OPS", "OPS-12", self.body)["status"], "In progress")

    def test_mismatch_and_malformed_response(self):
        for body in (
            None, [], {}, dict(self.body, idReadable="OPS-8"),
            dict(self.body, project={"shortName": "private"}), dict(self.body, project=[]),
            dict(self.body, summary=" "), dict(self.body, description=["private"]),
            dict(self.body, customFields={}), dict(self.body, customFields=[None]),
            dict(self.body, customFields=[dict(self.state, value=[])]),
            dict(self.body, customFields=[dict(self.state, value={"name": 1})]),
            *({k: v for k, v in self.body.items() if k != key} for key in self.body),
        ):
            with self.subTest(body=body), self.assertRaises(ValueError) as error:
                adapter.parse_issue("OPS", "OPS-12", body)
            self.assertNotIn("private", str(error.exception))
