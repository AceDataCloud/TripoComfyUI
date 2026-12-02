# Ace Tripo 3D for ComfyUI

[中文](docs/README.zh-CN.md)

![Tripo product artwork](assets/logo-400.png)

Build a Tripo asset with an Ace Data Cloud application key, then recover the original job from any Ace integration. The lookup node returns task state, progress and an HTTPS GLB result link. Save the finished GLB and open it with ComfyUI's native Load 3D node.

## Install

1. Place this package under ComfyUI custom_nodes and install requirements with the Python environment that runs ComfyUI.
2. Enable [Tripo 3D](https://platform.acedata.cloud/services/tripo) for an [Ace Data Cloud application key](https://platform.acedata.cloud/console/applications). Set ACEDATACLOUD_API_TOKEN on the ComfyUI process and restart it. Workflow files contain the node settings and the task ID only.
3. Add the nodes from **Ace Data Cloud / Tripo 3D** or drag the [example workflows](https://github.com/AceDataCloud/TripoComfyUI/tree/main/examples) into ComfyUI.

## Nodes

- **Ace Tripo · Submit Text to 3D** makes one asynchronous generation request and emits the original task ID. A new generation can incur an Ace charge.
- **Ace Tripo · Read Original Task** checks one existing Ace task UUID. Run this node with the saved ID to refresh task state independently from generation. A complete unwrapped GLB is returned as a link. Pending, failed, missing and completed results without GLB have their own status.

The only API destination is the documented [Ace Tripo API](https://docs.acedata.cloud/openapi/tripo.json). Prompt, model settings and the original task identifier are sent to Ace Data Cloud. Result links are passed to the workflow as data. Use the authorized application key for the task you want to open.
