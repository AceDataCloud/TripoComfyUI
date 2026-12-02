import json
from urllib.parse import urlsplit
from uuid import UUID

import requests

API = "https://api.acedata.cloud"
MODELS = (
    "v3.1-20260211",
    "v3.0-20250812",
    "v2.5-20250123",
    "P1-20260311",
    "P2-20260801",
)
TEXTURES = ("standard", "none")
MAX_RESPONSE = 2 * 1024 * 1024
HTTP_ERRORS = {
    400: "Ace Tripo rejected the request.",
    401: "The Ace application key is invalid.",
    403: "The Ace application key lacks permission or balance.",
    404: "The original Ace Tripo task was not found.",
    429: "Ace Tripo rate limit reached. Try again later.",
}


def task_id(value):
    try:
        if isinstance(value, str) and len(value) == 36:
            return str(UUID(value))
    except ValueError:
        pass
    raise RuntimeError("Supply the original Ace Tripo task UUID.")


def result_url(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 8192:
        return ""
    if any(char.isspace() or ord(char) < 32 for char in value):
        return ""
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        return ""
    if (
        parsed.scheme == "https"
        and parsed.hostname
        and parsed.username is None
        and port != 0
    ):
        return value
    return ""


def task_result(payload, requested):
    if payload == {}:
        return requested, "unresolved", 0, ""
    if not isinstance(payload, dict) or task_id(payload.get("id")) != requested:
        raise RuntimeError("The response did not match the original Ace Tripo task.")
    progress = payload.get("progress")
    progress = progress if type(progress) is int and 0 <= progress <= 100 else 0
    response = payload.get("response")
    if response is None or response == {}:
        return requested, "pending", progress, ""
    if (
        not isinstance(response, dict)
        or task_id(response.get("task_id")) != requested
        or not payload.get("trace_id")
        or payload["trace_id"] != response.get("trace_id")
        or type(response.get("success")) is not bool
    ):
        raise RuntimeError("Ace Tripo returned an invalid original task result.")
    if response["success"] is False:
        return requested, "failed", progress, ""
    assets = response.get("data")
    if isinstance(assets, list):
        for asset in assets:
            if (
                isinstance(asset, dict)
                and asset.get("format") == "GLB"
                and not asset.get("container")
            ):
                link = result_url(asset.get("model_url"))
                if link:
                    return requested, "completed", 100, link
    return requested, "completed_without_glb", 100, ""


class TripoClient:
    def __init__(self, token):
        token = token.strip() if isinstance(token, str) else ""
        if not token or any(char.isspace() for char in token):
            raise RuntimeError(
                "Set ACEDATACLOUD_API_TOKEN to your Ace application key."
            )
        self.token = token

    def request(self, path, body):
        try:
            with requests.post(
                API + path,
                headers={
                    "Authorization": f"Bearer {self.token}",
                    "Accept": "application/json",
                },
                json=body,
                timeout=(4, 25),
                allow_redirects=False,
                stream=True,
            ) as response:
                if response.status_code not in (200, 202):
                    raise RuntimeError(
                        HTTP_ERRORS.get(
                            response.status_code, "Ace Tripo did not return a result."
                        )
                    )
                raw = bytearray()
                for chunk in response.iter_content(chunk_size=65536):
                    raw.extend(chunk)
                    if len(raw) > MAX_RESPONSE:
                        raise RuntimeError(
                            "The Ace Tripo response exceeded the node size limit."
                        )
        except requests.RequestException:
            raise RuntimeError("The connection to Ace Tripo failed.") from None
        try:
            return json.loads(raw)
        except (ValueError, RecursionError):
            raise RuntimeError("Ace Tripo returned an invalid response.") from None

    def submit(self, prompt, model, texture):
        prompt = prompt.strip() if isinstance(prompt, str) else ""
        if not 1 <= len(prompt) <= 1024:
            raise RuntimeError("Enter a model prompt of 1 to 1024 characters.")
        if model not in MODELS or texture not in TEXTURES:
            raise RuntimeError("Choose a supported Tripo model and texture mode.")
        data = self.request(
            "/tripo/generations",
            {
                "action": "generate",
                "prompt": prompt,
                "model": model,
                "texture": texture,
                "async": True,
            },
        )
        if isinstance(data, dict):
            return task_id(data.get("task_id"))
        raise RuntimeError("Ace Tripo did not return an original task ID.")

    def retrieve(self, value):
        requested = task_id(value)
        return task_result(
            self.request("/tripo/tasks", {"action": "retrieve", "id": requested}),
            requested,
        )
