---
name: t3-orchestrate
description: 通过 T3 Code 把工作派给独立 Agent 或指定模型，并跟踪、验收和结案。用户要求调用另一个 Agent（如 Codex 调用 Claude Haiku、Claude Code 调用 Codex）、多 Agent 分工或独立评审时使用。
---

# T3 Code 多 Agent 编排

宿主负责目标、权限、验收和整合，T3 Code 负责启动 Agent、保留会话和交付结果。用户选择的 Agent、模型、推理选项和执行位置优先。选用本技能后，走下列 T3 入口之一，并以 T3 返回的派发回执和回合结果作为验收证据。直接调用提供方 CLI 或宿主自带的子代理属于另一次执行，改用这些入口须由用户另行指定。

## 选择入口

用已知的 T3 MCP 或宿主 ACP 按方法名直调，禁止在上下文里搜索或枚举宿主工具、MCP 工具。需要同机 CLI 或外部连接时，看[连接与权限](references/connection.md)。

按目标机器和是否需要原生完成卡片选择：

| 入口 | 适用 | 父子关系 | 父会话完成卡片 | 结案 |
| --- | --- | --- | --- | --- |
| [`delegate_task`](references/t3-mcp.md#派发子任务) | 有有效父会话；本机，或已链接环境（传 `target.environmentId`） | 有 | 需要完成通知时用 `mode: "async"`；`wait` 通常由调用直接返回结果 | `t3_thread_organize` |
| [`t3_thread_launch`](references/t3-mcp.md#模型和顶层工作线程) | 外部会话，或明确要独立顶层线程；可传 `environmentId` | 无，`delegatedFrom` 只记来源 | 无 | `t3_thread_organize` |
| [同机 CLI `start`](references/connection.md#同机-cli) | 只能在目标机器本地执行 | 无 | 无 | 无命令，见[结案](references/t3-mcp.md#结案) |

目标机器未链接时，用 `t3_environment_link` 请用户在卡片中确认（配对码只在卡片里填）；没有链接能力时提示用户开启 Settings → Labs → Linked environments。只能走同机 CLI 时，派发前告诉用户这一入口没有卡片和结案命令。`threadId` 属于各自的环境，跨环境调用带对应的 `environmentId`。

用户要查看、发送消息给已有线程、续接原会话或操作线程本身时，用 [t3-threads](../t3-threads/SKILL.md)。

## 派发与验收

1. 给每个 Agent 一份可独立执行的任务简报。写清目标、项目和基线、必要输入、可写范围、验收命令、预期交付，以及何时该请求决定。只读任务明确要求仅读取和报告。附上必要上下文，T3 子任务从简报开始。要求汇报实际改动、验证结果及阻塞，并在本任务内独立完成，除非明确授权再次委派。
2. 按依赖派发。可同时读同一工作区。并行写入使用互不重叠的文件范围或已授权的 T3 worktree，确认新 checkout 的基线包含所需提交。后续任务拿到已核验的上游结果后再派发。
3. 保存派发回执。**拿到链接就先在当前会话发一条派发更新，然后等待**。附任务、模型和 T3 返回的链接。内部子任务记录 `taskId`、`childThreadId` 和 `childRunId`，有 `next` 时按回执等待唤醒。外部线程固定 `threadId` 和 `runId`，按[等待和取消](references/t3-mcp.md#等待和取消)取结果。
4. 核对实际模型、回合终态、输出和验收证据。**本次新建的一次性工作线程在其交付物验收通过后，由编排方按[结案步骤](references/t3-mcp.md#结案)自动结案并读回 `settled: true`。** 派发前选好支持结案的入口。报告结果、阻塞、结案状态和 T3 链接。
