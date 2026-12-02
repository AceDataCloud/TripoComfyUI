import os

from .client import MODELS, TEXTURES, TripoClient


class AceTripoSubmitModel:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "model": (list(MODELS), {"default": MODELS[0]}),
                "texture": (list(TEXTURES), {"default": TEXTURES[0]}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("task_id",)
    FUNCTION = "submit"
    CATEGORY = "Ace Data Cloud/Tripo 3D"
    DESCRIPTION = (
        "Submit a text-to-3D request and return the original Ace Tripo task ID."
    )

    def submit(self, prompt, model, texture):
        return (
            TripoClient(os.environ.get("ACEDATACLOUD_API_TOKEN")).submit(
                prompt, model, texture
            ),
        )


class AceTripoRetrieveModel:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"task_id": ("STRING", {"default": ""})}}

    @classmethod
    def IS_CHANGED(cls, task_id):
        return float("nan")

    RETURN_TYPES = ("STRING", "STRING", "INT", "STRING")
    RETURN_NAMES = ("task_id", "status", "progress", "glb_url")
    FUNCTION = "retrieve"
    CATEGORY = "Ace Data Cloud/Tripo 3D"
    DESCRIPTION = (
        "Read an original Ace Tripo task and emit a GLB link when it is ready."
    )

    def retrieve(self, task_id):
        return TripoClient(os.environ.get("ACEDATACLOUD_API_TOKEN")).retrieve(task_id)


NODE_CLASS_MAPPINGS = {
    "AceTripoSubmitModel": AceTripoSubmitModel,
    "AceTripoRetrieveModel": AceTripoRetrieveModel,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "AceTripoSubmitModel": "Ace Tripo · Submit Text to 3D",
    "AceTripoRetrieveModel": "Ace Tripo · Read Original Task",
}
