# Agent Team 模型库

日常派发直接读本表；空格不临时查榜，结合团队验收记录判断升档。T3 提供方、模型与原生选项依据 2026-11-28 的能力查询和实际派发记录。价格与评分均为快照，更新时保留既有任务证据。

## 推荐配置

| 提供方实例 | 推荐层级（可空） | 模型与原生档位 | 计费渠道／价格索引 | 综合指数 | 编码 Agent 指数 | SWE-bench 解决率 | 用途与适用条件 | 验收与用量证据 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| codex | 复杂／审核 | `gpt-6.2-astra`, `reasoningEffort=xhigh`, `serviceTier=default` | openai/gpt-6.2-astra | 62 | 53.1 | 未知 | 本次候选最高综合分；$8/$40；上下文 >272k 按阶梯价上浮；适合实现兜底、设计评估和只读审核 | 无（初始化） |
| codex | 复杂 | `gpt-6.2-sol`, `reasoningEffort=high`, `serviceTier=default` | openai/gpt-6.2-sol | 55 | 47.5 | 未知 | 实现主力档；$2/$10；升到 xhigh/max 编码指数提升有限 | 无（初始化） |
| codex | 常规 | `gpt-6.2-sol`, `reasoningEffort=medium`, `serviceTier=default` | openai/gpt-6.2-sol | 52 | 45.4 | 未知 | 质量与成本平衡的默认实现配置 | 无（初始化） |
| codex | 实现备选 | `gpt-6.1-terra`，沿用提供方默认档位 [S8] | Codex 订阅额度未知，API 参考价 openai/gpt-6.1-terra | low 29 / medium 38 / high 43 / xhigh 45 / max 51 [S7] | max 49（Codex harness，v2.1 [S7]） | 未知 | Qoder 额度耗尽时的实现任务接手候选。适合视觉推理、图像输入与计算机操作 [S6] | T3 原生委派完成一次只读复核 [S8]。实现验收与用量暂无记录 |
| codex | 轻量 | `gpt-6-luna`, `reasoningEffort=low`, `serviceTier=default` | openai/gpt-6-luna | 10 | 未知（仅 max 25.9） | 未知 | 最低成本 $0.1/$0.5；只适合检索、摘要、简单改动 | 无（初始化） |
| acpRegistry_qoder_cli | 轻量／常规 | `dfmodel`, `reasoning_effort=high` | Qoder 订阅；映射 deepseek/deepseek-flash，API 价 $0.15/$0.60 仅供参考 | 29 | 未知（仅 max 36.8） | 未知 | 订阅内低成本实现；别名为 Qoder 渠道，底层映射未由渠道确认 | 无（初始化） |
| acpRegistry_qoder_cli | 复杂备选 | `dfmodel`, `reasoning_effort=max` | 同上 | 32 | 36.8 | 未知 | 能力上限低于 Codex 6.2 系；预算受限或订阅额度充足时用于复杂任务 | 无（初始化） |

`mode`（Qoder 权限模式）属于线程级设置，不写入模型档位。Codex 的 `serviceTier=priority/ultrafast` 溢价未在价格快照中核实。

Terra 的 OpenAI API 支持 `reasoning.effort=none/low/medium/high/xhigh/max`，默认 `medium`。当前 T3 实例可显式指定 `gpt-6.1-terra` 派发，T3 原生推理档位仍待确认。接手时沿用已成功的配置，省略推理档位。已有 Qoder 子线程的原线程切换尚未执行。[S5][S6][S8]

## 价格快照

单位美元／百万 token。[S4] 的既有条目抓取于 2026-11-28T05:48:45Z。Terra 采用 2026-11-28 核对的 OpenAI 官方 API 价 [S6]，Models.dev 请求超时。

| 价格索引 | 输入 | 输出 | 缓存读 | 缓存写 | 条件 |
| --- | --- | --- | --- | --- | --- |
| openai/gpt-6.2-sol | 2.00 | 10.00 | 0.10 | 2.50 | 标准价；输入 >272k 时 4.00／15.00／0.20／5.00 |
| openai/gpt-6.2-astra | 8.00 | 40.00 | 0.40 | 10.00 | 标准价；输入 >272k 时 16.00／60.00／0.80／20.00 |
| openai/gpt-6.1-terra | 1.00 | 5.00 | 0.05 | 1.25（30 分钟）／2.50（12 小时） | 标准文本 API 价。输入 >272k 时整单输入和缓存费率乘 2，输出费率乘 1.5 [S6] |
| openai/gpt-6-luna | 0.10 | 0.50 | 0.01 | 0.125 | 标准价；输入 >272k 时 0.20／0.75／0.02／0.25 |
| deepseek/deepseek-flash | 0.15 | 0.60 | 0.003 | 未列 | 推理输出 0.60（与输出同价，估算勿重复相加）；无上下文阶梯；Qoder 侧为订阅，API 价仅供参考 |

## 评分快照

综合指数为 [S1] v5.0.2，编码 Agent 指数为 [S2] v2.1，均为满分 100。SWE-bench Verified 取 [S3] 官方榜单同框架解决率。

| 模型 | 综合指数（逐档） | 编码 Agent 指数（逐档） | SWE-bench 解决率 | 备注 |
| --- | --- | --- | --- | --- |
| gpt-6.2-sol | low 41 / medium 52 / high 55 / xhigh 56 / max 57 / ultra 未知 | low 37.2 / medium 45.4 / high 47.5 / xhigh 49.8 / max 48.6 / ultra 未知 | 未知 | 编码指数为 Codex harness |
| gpt-6.2-astra | low 46 / medium 57 / high 60 / xhigh 62 / max 62 / ultra 未知 | low 35.6 / medium 49.1 / high 52.3 / xhigh 53.1 / max 53.5 / ultra 未知 | 未知 | 编码指数为 Codex harness |
| gpt-6.1-terra | none 30 / low 29 / medium 38 / high 43 / xhigh 45 / max 51 | max 49，其余未知 | 未知 | [S7] 综合指数 v5.0.2。编码 Agent 指数为 v2.1 的 Codex harness，采用公开表显示的整数值 |
| gpt-6-luna | low 10 / medium 18 / high 21 / xhigh 23 / max 28 | max 25.9；其余未知 | 未知 | AA 另测非推理 9，T3 未提供该档位 |
| deepseek-v4-1-flash-1017（dfmodel） | low 未知 / high 29 / max 32 / none（非推理）19 | max 36.8；其余未知 | 未知 | 编码指数为 DeepSeek Harness；T3 的 low 档 AA 未评测 |

## 来源与口径

- [S1] Artificial Analysis Intelligence Index v5.0.2，模型页逐档位分数；获取日期 2026-11-28。https://artificialanalysis.ai/models
- [S2] Artificial Analysis Coding Agent Index v2.1，由 FrontierCode-AA 2.0、Terminal-Bench 4.1、SWE-Atlas-QnA-AA 等权合成，每任务三次尝试；Codex 模型用 Codex harness，DeepSeek V4.1 Flash 用 DeepSeek Harness；获取日期 2026-11-28。https://artificialanalysis.ai/agents/coding-agents
- [S3] SWE-bench Verified 官方榜单及其数据文件，获取日期 2026-11-28；榜单中无上述模型条目，解决率记为未知。https://www.swebench.com/verified.html · https://raw.githubusercontent.com/swe-bench/swe-bench.github.io/master/data/leaderboards.json
- [S4] Models.dev 公开目录价格快照，获取时间 2026-11-28T05:48:45Z。https://models.dev/api.json
- [S5] T3 `orchestrator_capabilities`，获取日期 2026-11-28。对实例 `0596fbd3-7fd8-475a-80e3-4bb34a49a221` 精确搜索 `gpt-6.1-terra`，`codex` 支持原生子任务，查询返回 `models: []`。
- [S6] OpenAI GPT-6.1 Terra 模型页，API 档位、模态和价格，获取日期 2026-11-28。https://developers.openai.com/api/docs/models/gpt-6.1-terra
- [S7] Artificial Analysis 的 OpenAI 模型表和 Codex 对比表，获取日期 2026-11-28。https://artificialanalysis.ai/providers/openai · https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-qwen-code
- [S8] T3 原生 `delegate_task` 和 `task_status`，获取日期 2026-11-28。`providerInstanceId=codex`，请求模型与 `executedModel` 均为 `gpt-6.1-terra`，`options=[]`，状态 `completed`。[复核 Terra 模型条目](t3-thread://v2/0596fbd3-7fd8-475a-80e3-4bb34a49a221/thread:delegated-task:command%3Amcp%3Aa381ac23-e354-4fc4-9ed0-78788ea43046%3Adelegate-task%3Ab16b248c-b917-47bf-8c6b-f925c01c587e)

AA 的评测缺口包括 T3 的 `ultra` 档，以及 `gpt-6.1-terra`、`gpt-6-luna` 和 dfmodel 在 max 以外的编码指数。SWE-bench 无匹配条目。dfmodel 底层模型映射仍待 Qoder 确认。Codex `serviceTier` 溢价和 Qoder 订阅额度待核实。
