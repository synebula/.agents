# 全局 AI 技能库 (Skills For Real Engineers)

本目录由 `~/.agents/agent-init.sh` 统一管理，并分发至系统中的各大 AI CLI 客户端（Claude Code、Codex、Antigravity、Gemini CLI、Qoder 等）。

所有技能均采用官方**原生指令名称**，底层源码来源于开源项目 [Matt Pocock - Skills For Real Engineers](https://github.com/mattpocock/skills)，置于 `~/.agents/vendor/mattpocock-skills`（作为 Git Submodule 管理）。

---

## 🛠️ 已启用技能清单与功能速查

### 1. 方案设计与前置对齐 (Alignment)
- **[`/grill-me`](./grill-me)** (User-invoked): 纯对话无状态的想法压力测试。动手前让 Agent 穷追不舍地提问推演，消除隐形假设。
- **[`/grill-with-docs`](./grill-with-docs)** (User-invoked): 结合代码库盘问方案，并在过程中自动维护领域术语表（`GLOSSARY.md`）与架构决策（`ADR`）。
- **[`grilling`](./grilling)** (Model-invoked): 底层的多轮前沿问题（Frontier）盘问引擎原语。
- **[`domain-modeling`](./domain-modeling)** (Model-invoked): 提取领域核心概念，消除黑话与自造词，维护 `GLOSSARY.md`。
- **[`prototype`](./prototype)** (Model-invoked): 构建抛弃型原型（HTML 或轻量逻辑）验证不确定的交互或状态模型。

### 2. 需求拆解与高并发落地 (Specification & Execution)
- **[`/to-spec`](./to-spec)** (User-invoked): 汇总前期讨论共识，生成标准的技术规格说明书 Spec。
- **[`/to-tickets`](./to-tickets)** (User-invoked): 将 Spec 解析拆分为带有拓扑阻塞依赖的有向任务图（Task Graph）。
- **[`/implement-spec`](./implement-spec)** (User-invoked): **并发执行流水线**，读取任务图前沿，为每个 Ticket 启动独立工作树与子代理并发跑 TDD 并自动合并。

### 3. 高质量编码与科学排障 (Engineering Discipline)
- **[`tdd`](./tdd)** (Model-invoked): 经典 Red-Green-Refactor 循环，按垂直切片小步快跑，确保测试有效覆盖。
- **[`diagnosing-bugs`](./diagnosing-bugs)** (Model-invoked): **硬核排障**，强制“先写出能稳定复现的红灯测试脚手架，否则严禁瞎改代码”。

### 4. 代码审查与交付收尾 (Review & Delivery)
- **[`code-review`](./code-review)** (Model-invoked): 启动两个并行子代理，分别从“Spec 需求吻合度”与“代码规范/12项 Fowler 坏味道”双轴严格审查。
- **[`pr`](./pr)** (Model-invoked): 生成专业 Pull Request 描述，含变更证明与单向门/双向门风险研判。
- **[`/handoff`](./handoff)** (User-invoked): 会话上下文过长时，将上下文关键决策安全脱敏导出至 `/tmp`，方便无损接力。
- **[`/wait-what`](./wait-what)** (User-invoked): “停！我没听懂”，要求 Agent 补充上下文并用简明技术英语和项目通用术语重述。

### 5. 架构演进与元规范 (Architecture & Meta)
- **[`/improve-codebase-architecture`](./improve-codebase-architecture)** (User-invoked): 扫描代码库的深层模块化（Deep Modules）机会，输出可视化 HTML 报告。
- **[`codebase-design`](./codebase-design)** (Model-invoked): 践行《软件设计的哲学》的深层模块设计指导。
- **[`research`](./research)** (Model-invoked): 委托后台子代理向可信第一手来源进行事实调查。
- **[`writing-for-agents`](./writing-for-agents)** (Model-invoked): 编写供 AI Agent 消费的高质量规范指南。

---

## 🚀 经典研发工作流 (Workflow)

```text
[新想法] 
   ↓
/grill-with-docs  (结合代码库对齐边界与领域词汇)
   ↓
/to-spec & /to-tickets  (生成规格与有向任务图)
   ↓
/implement-spec  (多子代理并行执行任务并自动跑 tdd)
   ↓
/code-review  (双轴审查质量)
   ↓
/pr  (规范化交付)
```

---

## 🔄 上游更新维护

未来如果上游仓库有更新修复，只需在 `~/.agents` 根目录下执行：
```bash
git submodule update --remote vendor/mattpocock-skills
bash agent-init.sh
```
即可完成全端技能的无冲突同步更新。
