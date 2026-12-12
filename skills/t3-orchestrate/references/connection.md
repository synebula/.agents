# T3 Code 连接与权限

优先通过已经明确且可调用的 T3 MCP，或宿主提供的 ACP 按方法名直调。需要核对关联机器时，用同一连接调用 `t3_environment_links`，在相关方法上传目标的 `environmentId`。

版本和参数以当前服务为准：读 `t3_environment_read` 的 `serverVersion`，已链接的他机传其 `environmentId`；同机 shell 也可读 `$T3CODE_HOME/runtime/service-state.json` 的 `activeVersion`。升级会切换 `activeVersion`，二进制路径按它动态解析。

## ACP 会话桥

设置了 `T3_ACP_MCP_NODE` 的 T3 ACP 会话，可通过 shell 调用。会话身份和凭据由 T3 管理。

```bash
ELECTRON_RUN_AS_NODE=1 "$T3_ACP_MCP_NODE" ${T3_ACP_MCP_ENTRYPOINT:+"$T3_ACP_MCP_ENTRYPOINT"} \
  acp-mcp-call orchestrator_capabilities '{}'
```

按需替换最后两个参数为方法名和 JSON 参数。

## 同机 CLI

在 T3 服务所属的系统账号下使用官方 `t3 thread`。`t3-orchestrate/scripts/t3-thread` 依次从 `T3_ORCHESTRATE_BIN`、PATH 和 `service-state.json` 的 `activeVersion` 解析官方二进制（最后一种需要 `jq`），升级后照常可用；`--version` 显示解析到的版本。脚本从编排技能实体目录取绝对路径。CLI 通过 T3 管理短期认证。

```bash
runner="/absolute/path/to/t3-orchestrate/scripts/t3-thread"
"$runner" list --project "$project" --json
"$runner" show --json --messages 0 "$thread_id"
"$runner" start --provider "$instance" --model "$model" --title "$title" --json "$project" - < "$brief"
"$runner" send --wait --json "$thread_id" - < "$followup"
```

- 项目可用已注册的 ID、项目内路径或 `.`。`start` 使用项目默认权限，可用 `--worktree <base-ref>` 和可重复的 `--option id=value`。模型和权限需符合用户要求，例如本机 Claude Haiku 的实例为 `claudeAgent`，模型为 `claude-haiku-5-5`，以实际服务为准。
- `send` 使用现有线程设置并始终提交后续回合，`--wait` 用于等回复。退出码 1 表示调用错误或回合失败，2 表示需要去 T3 处理请求。保留长命令的执行句柄，继续等同一命令。
- `show --json` 顶层只有 `error`、`messages`、`thread`，没有 `recentRuns`：回合终态看 `thread.status`、`latestRunId`、`settled`，需要回合明细时用 MCP 的 `t3_thread_read`。`--messages 0` 只取状态，读最终回复用 `--messages 1`，排查时再加大。
- `start` 起的是普通顶层线程，没有 `delegatedFrom`、父会话完成卡片和结案命令。
- CLI 只有 `list`、`show`、`start`、`send`。活动明细、全文搜索、原生父子委派、队列编辑、上下文转移、结案等走 MCP 或 ACP。

## 外部 MCP 授权

用户选择外部 OAuth 时，按 T3 的 Settings → Sharing & access → **Use T3 Code in another app (MCP)** 获取地址与授权流程。批准的是该客户端在该环境的权限范围。已有有效授权可以复用。只读范围用于查找与读取，写操作使用覆盖对应动作的授权。

在对应宿主中按官方说明注册并批准连接。入口不可用时报告实际错误。

[T3 Code 外部 Agent 接入](https://github.com/pingdotgg/t3code/blob/v0.1.11/docs/user/outside-agents.md)
