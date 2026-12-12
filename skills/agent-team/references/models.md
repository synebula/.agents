# Agent Team 模型库

选型、核价时作参考证据读取。缺项结合[团队验收记录](#团队验收记录)判断，公开榜单在维护时刷新。T3 提供方、模型与原生选项依据能力查询 [S5][S9] 和实际派发记录。价格与评分均为快照，更新时保留既有任务证据。

## 推荐配置

| 提供方实例 | 推荐层级（可空） | 模型与原生档位 | 计费渠道／价格索引 | 综合指数 | 编码 Agent 指数 | SWE-bench 解决率 | 用途与适用条件 | 验收与用量证据 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| codex | 复杂／审核 | `gpt-6.3-astra`, `reasoningEffort=high`, `serviceTier=default` [S9] | openai/gpt-6.3-astra | 61 [S11] | 54 [S12] | 适合复杂实现、设计评估和只读审核。high 与 xhigh 的公开编码指数均为 54，榜单平均 API 成本分别为每任务 $2.15 和 $3.35 [S12]。跨模块事务、并发一致性等难以验证且误判代价高的任务可按需升到 xhigh | 6.3 暂无团队验收与用量记录 |
| codex | 复杂 | `gpt-6.2-sol`, `reasoningEffort=high`, `serviceTier=default` | openai/gpt-6.2-sol | 55 | 47.5 | 未知 | 实现主力档；$2/$10；升到 xhigh/max 编码指数提升有限 | 无（初始化） |
| codex | 常规 | `gpt-6.2-sol`, `reasoningEffort=medium`, `serviceTier=default` | openai/gpt-6.2-sol | 52 | 45.4 | 未知 | 质量与成本平衡的默认实现配置 | 无（初始化） |
| codex | 实现备选 | `gpt-6.1-terra`，派发记录 `options=[]`，实际档位未知 [S8] | Codex 订阅额度未知，API 参考价 openai/gpt-6.1-terra | low 29 / medium 38 / high 43 / xhigh 45 / max 51 [S7] | max 49（Codex harness，v2.1 [S7]） | 未知 | 适合机械迁移、批量改名、文档修订，以及 Qoder 额度耗尽时的实现任务接手。事务、并发、幂等、错误语义等正确性要求高的实现默认不派，改用 Sol。适合视觉推理、图像输入与计算机操作 [S6] | T3 原生委派完成一次只读复核，模型已核实，实际档位未知 [S8]。实现验收与用量暂无记录 |
| codex | 轻量 | `gpt-6-luna`, `reasoningEffort=low`, `serviceTier=default` | openai/gpt-6-luna | 10 | 未知（仅 max 25.9） | 未知 | 最低成本 $0.1/$0.5；只适合检索、摘要、简单改动 | 无（初始化） |
| acpRegistry_qoder_cli | 轻量／常规 | `dfmodel`, `reasoning_effort=high` | Qoder 订阅；映射 deepseek/deepseek-flash，API 价 $0.15/$0.60 仅供参考 | 29 | 未知（仅 max 36.8） | 未知 | 订阅内低成本实现；别名为 Qoder 渠道，底层映射未由渠道确认 | 无（初始化） |
| acpRegistry_qoder_cli | 复杂备选 | `dfmodel`, `reasoning_effort=max` | 同上 | 32 | 36.8 | 未知 | 能力上限低于 Codex 6.2 系；预算受限或订阅额度充足时用于复杂任务 | 无（初始化） |

`mode`（Qoder 权限模式）属于线程级设置，不写入模型档位。Codex 的 `serviceTier=priority/ultrafast` 溢价未在价格快照中核实。

Terra 的 OpenAI API 支持 `reasoning.effort=none/low/medium/high/xhigh/max`，默认 `medium`；T3 原生 `reasoningEffort` 为 `low/medium/high/xhigh/max/ultra`，默认 `low`。接手时可沿用已成功的配置，按任务难度显式指定档位。已有 Qoder 子线程的原线程切换尚未执行。[S5][S6][S8]

## 团队验收记录

2026-12-02，Gochen 公共 API 剪枝。以下线程使用 Codex 的 `serviceTier=priority`（Fast）。记录按实际角色和推理档位归属。本轮缺少可比较的耗时、费用和默认服务层样本。

| 任务与配置 | 验收结果 |
| --- | --- |
| ORM 写入契约。GPT-6.2 Sol medium 实现，Sol high 独立审核 | 九模块完成编译。审核用 SQLite 复现了驱动行数读取失败仍提交、首次 XP 投影缺少行数能力仍返回成功。这两项缺陷分别经事务回滚和写前拒绝用例复验关闭。[实现](t3-thread://v2/150e7155-314b-499f-a677-86abcea8a97f/thread:delegated-task:command%3Amcp%3Ace2da2b5-0713-430d-8f9c-0b6abf928cf2%3Adelegate-task%3Ar3-api-orm-1) · [审核](t3-thread://v2/150e7155-314b-499f-a677-86abcea8a97f/thread:delegated-task:command%3Amcp%3Ace2da2b5-0713-430d-8f9c-0b6abf928cf2%3Adelegate-task%3Ar3-review-ormrest-1) · [复验](t3-thread://v2/150e7155-314b-499f-a677-86abcea8a97f/thread:delegated-task:command%3Amcp%3Ace2da2b5-0713-430d-8f9c-0b6abf928cf2%3Adelegate-task%3Ar3-final-result-event) |
| 数据库事务所有权。GPT-6.2 Astra xhigh 实现，Astra high 独立审核，Sol high 定向复审 | 旧入口对照揭示了借用事务和批次原子性的缺口。首批七个复现通过后，定向复审仍通过单条批次失败和同池根连接两个反例发现遗漏。[实现](t3-thread://v2/150e7155-314b-499f-a677-86abcea8a97f/thread:delegated-task:command%3Amcp%3Ace2da2b5-0713-430d-8f9c-0b6abf928cf2%3Adelegate-task%3Ar3-api-db-1) · [审核](t3-thread://v2/150e7155-314b-499f-a677-86abcea8a97f/thread:delegated-task:command%3Amcp%3Ace2da2b5-0713-430d-8f9c-0b6abf928cf2%3Adelegate-task%3Ar3-review-db-1) · [复审](t3-thread://v2/150e7155-314b-499f-a677-86abcea8a97f/thread:delegated-task:command%3Amcp%3Ace2da2b5-0713-430d-8f9c-0b6abf928cf2%3Adelegate-task%3Ar3-final-db-target) · [修复](t3-thread://v2/150e7155-314b-499f-a677-86abcea8a97f/thread:delegated-task:command%3Amcp%3Ace2da2b5-0713-430d-8f9c-0b6abf928cf2%3Adelegate-task%3Ar3-db-bound-proof) |
| 事件载荷。GPT-6.2 Astra high 实现和独立审核，Astra xhigh 修复复制契约 | 统一 JSON 编码改变了内存读取的业务类型。旧调用对照复现了处理器行为变化。恢复具体类型后，等价重试和含私有字段的自定义副本又各需一个反例才能验收。[实现](t3-thread://v2/150e7155-314b-499f-a677-86abcea8a97f/thread:delegated-task:command%3Amcp%3Ace2da2b5-0713-430d-8f9c-0b6abf928cf2%3Adelegate-task%3Ar3-api-event-1) · [审核](t3-thread://v2/150e7155-314b-499f-a677-86abcea8a97f/thread:delegated-task:command%3Amcp%3Ace2da2b5-0713-430d-8f9c-0b6abf928cf2%3Adelegate-task%3Ar3-review-events-final) · [修复](t3-thread://v2/150e7155-314b-499f-a677-86abcea8a97f/thread:delegated-task:command%3Amcp%3Ace2da2b5-0713-430d-8f9c-0b6abf928cf2%3Adelegate-task%3Ar3-repair-events-final) · [等价重试与自定义副本](t3-thread://v2/150e7155-314b-499f-a677-86abcea8a97f/thread:delegated-task:command%3Amcp%3Ace2da2b5-0713-430d-8f9c-0b6abf928cf2%3Adelegate-task%3Ar3-event-idempotent-clone) |

## 价格快照

单位美元／百万 token。[S4] 的既有条目抓取于 2026-11-28T05:48:45Z。Terra 采用 2026-11-28 核对的 OpenAI 官方 API 价 [S6]，Models.dev 请求超时。Astra 6.3 采用 2026-12-12 的快照 [S10]。

| 价格索引 | 输入 | 输出 | 缓存读 | 缓存写 | 条件 |
| --- | --- | --- | --- | --- | --- |
| openai/gpt-6.2-sol | 2.00 | 10.00 | 0.10 | 2.50 | 标准价；输入 >272k 时 4.00／15.00／0.20／5.00 |
| openai/gpt-6.3-astra | 8.00 | 40.00 | 0.40 | 10.00（30 分钟）／20.00（12 小时） | 标准 API 价。输入 >272k 时整单按输入 16.00、输出 60.00、缓存读 0.80、缓存写 20.00（30 分钟）或 40.00（12 小时）计费。短上下文音频输入 8.00，缓存读 0.40 [S10] |
| openai/gpt-6.1-terra | 1.00 | 5.00 | 0.05 | 1.25（30 分钟）／2.50（12 小时） | 标准文本 API 价。输入 >272k 时整单输入和缓存费率乘 2，输出费率乘 1.5 [S6] |
| openai/gpt-6-luna | 0.10 | 0.50 | 0.01 | 0.125 | 标准价；输入 >272k 时 0.20／0.75／0.02／0.25 |
| deepseek/deepseek-flash | 0.15 | 0.60 | 0.003 | 未列 | 推理输出 0.60（与输出同价，估算勿重复相加）；无上下文阶梯；Qoder 侧为订阅，API 价仅供参考 |

## 评分快照

综合指数为 [S1] v5.0.2，编码 Agent 指数为 [S2] v2.1，均为满分 100。SWE-bench Verified 取 [S3] 官方榜单同框架解决率。

| 模型 | 综合指数（逐档） | 编码 Agent 指数（逐档） | SWE-bench 解决率 | 备注 |
| --- | --- | --- | --- | --- |
| gpt-6.2-sol | low 41 / medium 52 / high 55 / xhigh 56 / max 57 / ultra 未知 | low 37.2 / medium 45.4 / high 47.5 / xhigh 49.8 / max 48.6 / ultra 未知 | 未知 | 编码指数为 Codex harness |
| gpt-6.3-astra | low 43 / medium 57 / high 61 / xhigh 62 / max 64 / ultra 未知 / persistent 63 [S11] | low 34 / medium 50 / high 54 / xhigh 54 / max 55 / ultra 未知 / persistent 未知 [S12] | 未知 [S13] | 编码指数为 Codex harness，采用公开表显示的整数值。persistent 公开了 FrontierCode-AA 2.0 单项 48%，编码综合分暂无 [S11] |
| gpt-6.1-terra | none 30 / low 29 / medium 38 / high 43 / xhigh 45 / max 51 | max 49，其余未知 | 未知 | [S7] 综合指数 v5.0.2。编码 Agent 指数为 v2.1 的 Codex harness，采用公开表显示的整数值。T3 无 none 档，ultra 未评测 |
| gpt-6-luna | low 10 / medium 18 / high 21 / xhigh 23 / max 28 | max 25.9；其余未知 | 未知 | AA 另测非推理 9，T3 未提供该档位 |
| deepseek-v4-1-flash-1017（dfmodel） | low 未知 / high 29 / max 32 / none（非推理）19 | max 36.8；其余未知 | 未知 | 编码指数为 DeepSeek Harness；T3 的 low 档 AA 未评测 |

## 来源与口径

- [S1] Artificial Analysis Intelligence Index v5.0.2，模型页逐档位分数；获取日期 2026-11-28。https://artificialanalysis.ai/models
- [S2] Artificial Analysis Coding Agent Index v2.1，由 FrontierCode-AA 2.0、Terminal-Bench 4.1、SWE-Atlas-QnA-AA 等权合成，每任务三次尝试；Codex 模型用 Codex harness，DeepSeek V4.1 Flash 用 DeepSeek Harness；获取日期 2026-11-28。https://artificialanalysis.ai/agents/coding-agents
- [S3] SWE-bench Verified 官方榜单及其数据文件，获取日期 2026-11-28。该次快照所列模型均无匹配条目，解决率记为未知。https://www.swebench.com/verified.html · https://raw.githubusercontent.com/swe-bench/swe-bench.github.io/master/data/leaderboards.json
- [S4] Models.dev 公开目录价格快照，获取时间 2026-11-28T05:48:45Z。https://models.dev/api.json
- [S5] T3 `orchestrator_capabilities`。2026-11-28 在环境 `0596fbd3-7fd8-475a-80e3-4bb34a49a221` 精确搜索 `gpt-6.1-terra`，返回 `models: []`。2026-11-29 在环境 `150e7155-314b-499f-a677-86abcea8a97f` 搜索 `gpt-6`：`codex` 支持原生及跨提供方子任务；`gpt-6.2-sol`、`gpt-6.2-astra`、`gpt-6.1-terra` 的 `reasoningEffort` 为 `low/medium/high/xhigh/max/ultra`，`gpt-6-luna` 无 `ultra`。当时 `acpRegistry_qoder_cli` 处于禁用状态。
- [S6] OpenAI GPT-6.1 Terra 模型页，API 档位、模态和价格，获取日期 2026-11-28。https://developers.openai.com/api/docs/models/gpt-6.1-terra
- [S7] Artificial Analysis 的 OpenAI 模型表和 Codex 对比表，获取日期 2026-11-28。https://artificialanalysis.ai/providers/openai · https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-qwen-code
- [S8] T3 原生 `delegate_task` 和 `task_status`，获取日期 2026-11-28。`providerInstanceId=codex`，请求模型与 `executedModel` 均为 `gpt-6.1-terra`，`options=[]`，状态 `completed`。[复核 Terra 模型条目](t3-thread://v2/0596fbd3-7fd8-475a-80e3-4bb34a49a221/thread:delegated-task:command%3Amcp%3Aa381ac23-e354-4fc4-9ed0-78788ea43046%3Adelegate-task%3Ab16b248c-b917-47bf-8c6b-f925c01c587e)
- [S9] T3 `orchestrator_capabilities(search="gpt-6.3-astra")`，获取日期 2026-12-12。`codex` 可运行子任务，支持 `reasoningEffort=low/medium/high/xhigh/max/ultra/persistent`（默认 `medium`）和 `serviceTier=default/priority`（默认 `default`）。
- [S10] Models.dev 的 `openai/gpt-6.3-astra` 快照，获取时间 2026-12-12T08:44:00Z。OpenAI 官方价格页核对了长短上下文费率、缓存时长和音频费率。[Models.dev 目录](https://models.dev/api.json) · [OpenAI API 定价](https://developers.openai.com/api/docs/pricing?context-length=long&latest-pricing-expanded=true)
- [S11] GPT-6.3 Astra 的 Artificial Analysis Intelligence Index v5.0.2，获取日期 2026-12-12。常规档位取 OpenAI 提供方表，persistent 取发布评测。[逐档分数](https://artificialanalysis.ai/providers/openai) · [发布评测](https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence)
- [S12] GPT-6.3 Astra 的 Artificial Analysis Coding Agent Index v2.1，Codex harness，获取日期 2026-12-12。[逐档分数与成本](https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-claude-code)
- [S13] SWE-bench Verified 官方榜单及数据文件，2026-12-12 未找到 GPT-6.3 Astra 的对应条目。[官方榜单](https://www.swebench.com/verified.html) · [榜单数据](https://raw.githubusercontent.com/swe-bench/swe-bench.github.io/master/data/leaderboards.json)

AA 的评测缺口包括 T3 的 `ultra` 档，以及 `gpt-6.1-terra`、`gpt-6-luna` 和 dfmodel 在 max 以外的编码指数。SWE-bench 无匹配条目。dfmodel 底层模型映射仍待 Qoder 确认。Codex `serviceTier` 溢价和 Qoder 订阅额度待核实。
