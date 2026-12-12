# T3 编排接口

通过[已知连接](connection.md)直调，调用时沿用派发回执中的 ID 和环境。已有会话的查找、发送和管理见[线程接口](../../t3-threads/references/thread-operations.md)。

## 派发子任务

- 当实例或选项待确认时，调用 `orchestrator_capabilities({})` 取得有效的 `parentThreadId`、`appOwnedSubagents` 和目标的 `canRunChildTask` 或 `canRunCrossProviderChildTask`。本机常用的实例为 `codex`、`claudeAgent`，以实际服务返回为准。
- 调用 `delegate_task({ task, title, target: { providerInstanceId, model, options }, mode, clientRequestId })`。选项用提供方实际支持的 ID，例如 Codex 的 `reasoningEffort` 或 Claude 的 `effort`。需要独立 checkout 时加 `isolation: "worktree"`。
- 需要在父会话看到可点击的原生完成卡片，或要并行推进时，用 `mode: "async"`，T3 会发完成通知。短任务可用 `mode: "wait"`，结果通常通过调用直接返回。异步回执有 `next` 时按回执等待唤醒；等待期间继续其他独立工作。
- 后续工作先选上下文。依赖原线程的推理时续接，例如澄清、对齐分歧或核对它自己的发现是否关闭，按[线程发送](../../t3-threads/references/thread-operations.md#发送等待与停止)发给原线程。需要独立于原结论时另开派发，例如审核它参与提出的修改或做最终签收。用户的措辞指向同一上下文时按用户要求。
- `clientRequestId` 只用于派发幂等：每次新派发用新键。回执丢失时先检查是否已有任务，重试使用相同调用身份、参数和键。

## 模型和顶层工作线程

- 外部分派或明确要单独的顶层工作线程时，用 `t3_thread_launch({ projectId, title, message, modelSelection: { instanceId, model, options }, runtimeMode, clientRequestId })`。可用 `t3_project_list` 核对项目。项目缺省且为外部会话时，可显式使用 `scratch: true` 代替 `projectId`，然后省略工作区策略。
- `modelSelection.options` 是 `[{ id, value }]`，与 `delegate_task.target.options` 的键值形式不同。运行模式需符合用户要求；需要人审时选 `approval-required`。
- 独立 checkout 用 `workspaceStrategy: { type: "worktree", baseRef }`，绑定已有 worktree 用 `{ type: "existing_worktree", worktreePath }`。默认项目根目录。指定分支时遵循用户要求，依赖未发布提交时用本地基线。独立 worktree 不带父 checkout 的未提交工作。
- 只有同机 CLI 时，按[同机 CLI](connection.md#同机-cli)启动。启动回执带 `threadId` 和 `runId`，用 `show --json` 取 `.thread.link`。CLI 无幂等键，提交前用可追踪标题，响应丢失时先查原项目，确认失败后再重试。

## 等待和取消

- 内部任务优先遵循回执的 `next`。没有唤醒指引、仍需确认时用 `task_status({ taskId })`。取消编排子任务用 `task_cancel({ taskId })`，然后核对终态。
- 顶层工作线程用 `t3_thread_wait({ threadId, runId, timeoutMs })` 等原回合，按回执和[等待说明](../../t3-threads/references/thread-operations.md#发送等待与停止)取结果。取消指定的顶层回合用 `t3_thread_interrupt`。CLI 启动的线程可以用 `show` 核对同一回合。
- 按用途控制读回量。内部任务的结果以唤醒通知或 `task_status` 的 `summary` 为准，不再读线程。顶层回合完成后用 `t3_thread_read({ threadId, limit: 1, runLimit: 1, maxCharsPerItem })` 读最终回复，`maxCharsPerItem` 按预期回复长度设置，核对该条目的 `runId` 属于目标回合；外部调用另按[读取方向](../../t3-threads/references/thread-operations.md#查找和读取)传 `beforePosition`。回复被截断时只按该项的 `itemId` 和 `textOffset` 续读。只确认状态时用下文结案的状态读取。排查异常时再读 `activity` 或扩大范围。
- 有待回答问题时，按[待答问题](../../t3-threads/references/thread-operations.md#队列和待答问题)获取原文并交给用户。权限审批由用户在 T3 处理。结束后核对实际模型、任务结果与验收证据。

## 结案

编排方负责结案，工作代理按原简报交付。工作代理只读、只输出文本或禁止执行命令时，编排方仍执行结案。仅处理本次新建且成功的一次性工作线程。用户要求保留、已续接供后续工作、失败或仍有待办时保留线程。

例如，实现回合已完成、该切片仍在等待已安排的独立终审时，先记录实现结果并保留线程。需要返工就续接原实现线程；该切片验收通过后即可结案，无需等待无关切片。

1. 用回执的 `childThreadId` 或 `threadId` 做状态读取：`t3_thread_read({ threadId, limit: 1, runLimit: 1, maxCharsPerItem: 1 })` 或同机 CLI 的 `t3-thread show --json --messages 0`（字段见[同机 CLI](connection.md#同机-cli)，确认 `latestRunId` 是目标回合）。确认原回合成功且仍是目标回合，没有待审批、待回答、排队回合、待完成的后台工作或仍在追踪的 PR。需要查队列时用 `t3_queue` 的 `list`。
2. 若 `thread.settled` 为 `false`，通过同一已授权的连接直调 `t3_thread_organize({ threadId, action: "settle" })`。指定的是工作线程 ID。跨已关联环境时带目标 `environmentId`。
3. 用同样的状态读取再读同一线程，只有 `thread.settled === true` 才报告已结案。失败时保留任务结果并报告实际错误。

只有同机 CLI 时，派发前说明这一入口缺少结案命令。如果工作代理拥有已知可直调的原生 MCP 或 ACP，且简报允许它调用，可让它在发最终回复前用 `t3_thread_organize({ action: "settle" })` 省略 `threadId` 登记自结案。得到 `settlesWhenTurnEnds: true` 后，编排方仍在回合结束后验证。其他情况下保留结果和线程链接，报告结案入口不可用。

T3 编排约定见 [T3 Code v0.1.11 内置编排说明](https://github.com/pingdotgg/t3code/blob/v0.1.11/packages/provider-core/src/server/orchestrationInstructions.ts)。任务简报、回执追踪、阻塞反馈和验收流程参考了 Orca 的协调器与 worker 约定。[Orca Orchestration](https://orca.dev/docs/cli/orchestration)
