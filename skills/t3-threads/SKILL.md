---
name: t3-threads
description: "处理 T3 Code 线程及跨会话通信。用户要查找、阅读、复盘、新建或管理 T3 线程，给已有会话发消息或续接（t3_thread_send），等待、中断回合，或转移会话上下文时使用。"
---

# T3 Code 线程与通信

按用户意图操作指定线程。使用已知的 T3 MCP 或宿主 ACP 按方法名直调，禁止在上下文中搜索或枚举宿主工具、MCP 工具。同机可用官方 CLI 的 `list`、`show`、`start`、`send`。按需看[连接与权限](../t3-orchestrate/references/connection.md)和[线程接口](references/thread-operations.md)。

| 用户要做什么 | 使用方法 |
| --- | --- |
| 查旧会话、接手、排查进度 | 有链接或 ID 用 `t3_thread_read`。有原话或标题用 `t3_thread_search`。按项目或查子线程用 `t3_thread_list`。 |
| 给某个会话发消息、让它继续 | 核对目标后用 `t3_thread_send`。后续任务用 `mode: "queue"`。只在用户明确要改变正在执行的回合时用 `steer`，明确要打断重来时用 `restart`。 |
| 看某一轮何时完成、停止某一轮 | 用回执的 `runId` 调用 `t3_thread_wait` 或 `t3_thread_interrupt`，再读回结果。 |
| 管理线程、传递上下文 | 按需使用[队列和待答问题](references/thread-operations.md#队列和待答问题)、[组织与配置](references/thread-operations.md#组织与配置)、[上下文转移](references/thread-operations.md#上下文转移)或[附件消息](references/thread-operations.md#附件消息)。 |
| 明确要求新开独立顶层会话 | 用 `t3_thread_launch`。需要从已有会话继承上下文时，用 `t3_thread_transfer` 的 `fork`。各入口的跨机器、完成卡片和结案能力见 [t3-orchestrate 的入口表](../t3-orchestrate/SKILL.md#选择入口)。 |

保留目标的 `environmentId` 和 `threadId`，给用户展示 T3 返回的可点击链接。默认读少量 `messages`，排查工具或完成通知时再读 `activity`。发送或管理前核对目标和用户要求，只有需要跟进的消息才等待。报告实际投递状态和 `runId`。

需要独立 Agent 执行任务、分工或评审时，使用 [t3-orchestrate](../t3-orchestrate/SKILL.md)。自己的编排子任务按 `taskId` 验收和取消，成功的一次性工作线程由编排方结案。
