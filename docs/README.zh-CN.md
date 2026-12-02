# Ace Tripo 3D for ComfyUI

![Tripo 产品图](../assets/logo-400.png)

将提示词提交为 Ace Tripo 3D 任务，使用原任务 ID 回读状态、进度及 GLB 链接。保存已完成的 GLB 后，可以用 ComfyUI 内置 Load 3D 打开。

将包放入 ComfyUI 的 custom_nodes，用 ComfyUI 自己的 Python 环境安装依赖。在 [Ace 控制台](https://platform.acedata.cloud/console/applications) 为应用密钥开通 Tripo，将密钥放到 ComfyUI 进程的 ACEDATACLOUD_API_TOKEN 环境变量，然后重启。导出的工作流保存节点配置及任务 ID。

提交节点发起一次可能计费的异步请求。查询节点可单独使用已有 UUID，按原任务回读。模型链接作为工作流数据输出。
