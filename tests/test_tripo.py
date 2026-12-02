import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from client import API, MODELS, TripoClient, task_result  # noqa: E402

ID = "7c501784-78b4-427e-bb4d-f16272a771d0"
OTHER = "b9c9b13f-58e7-4e84-b0de-5c7b8fb880da"
GLB = "https://assets.example.test/model.glb"


class Reply:
    def __init__(self, value=None, status=200):
        self.body = json.dumps(value).encode()
        self.status_code = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def iter_content(self, chunk_size):
        yield self.body


def completed(*assets):
    return {
        "id": ID,
        "trace_id": "fixture",
        "progress": 99,
        "response": {
            "task_id": ID,
            "trace_id": "fixture",
            "success": True,
            "data": list(assets),
        },
    }


class TripoTests(unittest.TestCase):
    def setUp(self):
        self.client = TripoClient("unit-test-key")

    @patch("client.requests.post")
    def test_submit_once_and_retrieve_original_id(self, post):
        post.side_effect = [
            Reply({"task_id": ID}, 202),
            Reply(completed({"format": "GLB", "model_url": GLB})),
        ]
        ident = self.client.submit("Low-poly house", MODELS[0], "standard")
        self.assertEqual(self.client.retrieve(ident), (ID, "completed", 100, GLB))
        self.assertEqual(
            [x.args[0] for x in post.call_args_list],
            [API + "/tripo/generations", API + "/tripo/tasks"],
        )
        self.assertEqual(
            [x.kwargs["json"] for x in post.call_args_list],
            [
                {
                    "action": "generate",
                    "prompt": "Low-poly house",
                    "model": MODELS[0],
                    "texture": "standard",
                    "async": True,
                },
                {"action": "retrieve", "id": ID},
            ],
        )
        self.assertTrue(
            all(not call.kwargs["allow_redirects"] for call in post.call_args_list)
        )

    def test_task_status_variants(self):
        self.assertEqual(task_result({}, ID), (ID, "unresolved", 0, ""))
        self.assertEqual(
            task_result({"id": ID, "progress": 37}, ID), (ID, "pending", 37, "")
        )
        failed = {
            "id": ID,
            "trace_id": "fixture",
            "progress": 44,
            "response": {"task_id": ID, "trace_id": "fixture", "success": False},
        }
        self.assertEqual(task_result(failed, ID), (ID, "failed", 44, ""))

    def test_terminal_rig_checks_and_zip_are_distinct(self):
        payload = completed(
            {"format": "GLB", "container": "ZIP", "model_url": GLB}, {"riggable": True}
        )
        self.assertEqual(
            task_result(payload, ID), (ID, "completed_without_glb", 100, "")
        )
        with self.assertRaisesRegex(RuntimeError, "original Ace Tripo task"):
            task_result({"id": OTHER}, ID)
        payload["response"]["task_id"] = OTHER
        with self.assertRaisesRegex(RuntimeError, "invalid original task"):
            task_result(payload, ID)

    def test_non_https_and_embedded_credentials_are_not_returned(self):
        for bad in [
            "http://assets.example.test/model.glb",
            "https://user@assets.example.test/model.glb",
            "",
        ]:
            with self.subTest(bad=bad):
                self.assertEqual(
                    task_result(completed({"format": "GLB", "model_url": bad}), ID),
                    (ID, "completed_without_glb", 100, ""),
                )

    @patch("client.requests.post")
    def test_invalid_inputs_never_send_a_request(self, post):
        for prompt, model, texture in [
            ("", MODELS[0], "standard"),
            ("x" * 1025, MODELS[0], "standard"),
            ("ok", "other", "none"),
        ]:
            with self.assertRaises(RuntimeError):
                self.client.submit(prompt, model, texture)
        with self.assertRaisesRegex(RuntimeError, "original Ace Tripo task UUID"):
            self.client.retrieve("bad-task")
        post.assert_not_called()

    @patch("client.requests.post")
    def test_failure_is_sanitized_and_not_retried(self, post):
        for http, error in [
            (302, "did not return"),
            (403, "permission"),
            (429, "rate limit"),
        ]:
            post.reset_mock()
            post.return_value = Reply({"private": "unit-test-key"}, http)
            with self.assertRaisesRegex(RuntimeError, error) as caught:
                self.client.retrieve(ID)
            self.assertNotIn("unit-test-key", str(caught.exception))
            post.assert_called_once()
