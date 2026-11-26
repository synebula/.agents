---
name: frontend-style
description: 前端架构与编码风格（React + TypeScript + MobX + antd）。前端设计、实现、重构或评审开始前必读；做中后台页面时再读 admin-spec.md，做视觉或交互设计时再读 ui.md。
---

# 前端编码风格

目标有三个：业务流程一眼可读，通用能力沉淀在基础设施里，扩展通过契约接入。本文提炼自 ems-ui 和 data-hub-ui 的实际做法。

优先级：用户当前要求 > 项目约定 > 本文件 > 社区惯例。在已有项目里工作时，先读相邻实现，在任务范围内保持一致，不擅自全局改名或改造架构。遇到实质冲突，先说明取舍。

按任务继续读：
- 中后台的列表、详情、表单页，以及操作位置、弹层选型、反馈 → [admin-spec.md](admin-spec.md)
- 视觉层级、令牌、可访问性、UI 验收 → [ui.md](ui.md)

## 1. 分层是硬要求

项目已有 service / model / page / component 分工时，按各层实际承担的职责组织代码。

底线不因功能小而放松：
- 接口地址、请求方法和 DTO 转换留在 service；
- 共享的业务状态和用例编排放在 model；
- 组件里不写请求细节，不把业务规则写进 JSX。

| 层 | 放什么 | 典型位置 |
|---|---|---|
| service | 接口地址、请求方法、DTO 与领域模型之间的转换 | `services/<domain>/` |
| model | MobX store：业务状态、用例编排（加载、提交、刷新）、派生值 | `models/<domain>/`，在 `models/index.ts` 汇总 |
| page | 读取路由与权限，组合各区块，处理用户操作 | `pages/<module>/` |
| component | 只接收数据和回调的展示单元 | 先放模块内 `components/`，跨模块稳定复用后再提到全局 |
| 基础设施 | 请求封装、通用 CRUD、通用表格与表单、消息提示、运行时 | `components/Stars`、`runtime/`、`utils/request` 一类 |

- 页面上的一次性操作可以直接调用 service，例如 servers 页调用 `toggleServerStatus(id)`。当操作涉及共享业务状态或需要编排多个业务步骤时，由页面调用 model，再由 model 调用 service。
- service 独立于 UI。展示组件通过 props 接收数据和回调，由页面决定如何响应操作。
- 纯业务规则（计算、状态转换、视图模型推导）写成不依赖框架的纯函数或 model 方法，方便单测。
- 页面不拼接口地址，不把业务判断写进 JSX，不在渲染过程中产生副作用。

## 2. 通用能力沉淀，业务代码保持薄

项目已有的通用基建是第一选择。项目里没有这类基建时，沿用项目现有做法，不照搬下面的示例另造一套。下面是现有项目的写法：

```ts
// service：标准资源由工厂按约定生成，额外接口单独导出
export const services = StarService(server, request)('servers');
export const toggleServerStatus = (id: number) =>
  starRequest(`${server}/servers/${id}/status/toggle`, { method: 'PUT' });

// model：继承通用 CRUD 模型，只写本业务特有的用例
export default class Servers extends StarModel {
  constructor() {
    super(services);
  }
}

// page：一份列配置同时驱动表格、查询表单和编辑表单
<PageTable model={servers} columns={columns} toolbar={{ add: true }} operation={{ edit: true, remove: true }} />;
export default connect(({ servers }: Models) => ({ servers }))(ServerPage);
```

- 标准 CRUD 用"工厂 + 基类 + 声明式配置"表达，业务文件只写和通用逻辑不同的部分。
- 单个业务特有的交互留在模块内，例如审批页用现有表单组件收集驳回理由。多个模块的提交、校验和反馈语义一致时，再提取共用流程，并同步更新相关调用方。
- 横切关注点在基建里解决一次，包括认证、错误提示、加载态、请求竞态、分页与排序的参数约定、DTO 归一化。业务 model 不在每个方法里手写会话校验、请求代次或 try/catch 提示。

## 3. 扩展靠契约和注册表

当存在多种同类实现、需要在运行时选择实现、或者要开放给后续扩展时，用"接口 + 注册表"。参照 boards 模块：

```ts
export interface IWidgetPlugin {
  kind: WidgetKind;
  label: string;
  defaultSize: { w: number; h: number };
  Component: React.ComponentType<WidgetComponentProps>;
  ConfigForm?: React.ComponentType<WidgetConfigFormProps>;
}

WidgetRegistry.registerAll(ALL_BUILTIN_WIDGET_PLUGINS);
```

- 契约先行：先定接口（用 `I` 前缀）、键的含义和行为语义，再写实现。内建实现和扩展实现走同一份契约。
- 注册表要写清楚：
  - 键表示什么；
  - 什么时候注册；
  - 重复注册怎么处理（默认报错，不静默覆盖）；
  - 生命周期和清理。
- 每个实现一个目录，自带组件、配置表单和默认值。新增一种实现时，核心代码不用改。
- 扩展点的数量要对应真实的变化点。只有一种实现、也看不到第二种时，直接写，不预先搭插件体系。
- 插件之间通过事件或扩展点协作，不访问彼此或平台的内部实现。单个插件失败时降级为警告，不影响其他插件。

## 4. 状态归位

- **服务端数据**（列表、分页、详情）：由 model 持有，跟随模块生命周期。
- **查询与路由状态**（页码、筛选、排序、当前资源）：需要分享或刷新后恢复的，同步到 URL。
- **界面状态**（弹窗、页签、表单草稿）：用 `useState` 或表单组件管理，放在离使用处最近的地方。
- **派生数据**（统计、格式化文案、过滤结果）：用 `computed` 或纯函数计算，不重复存储。

规则：

- 局部优先。只有一个组件用的状态留在组件里，出现第二个使用者时再提升。
- 缓存：单据、库存、余额、审批状态和权限数据默认不缓存。字典和基础档案可以缓存，前提是带版本校验，写方成功后让缓存失效；登出、切换组织或权限变化时全部清空。
- 竞态：会被快速重复触发的查询（搜索、切换筛选、切换实体），要防止旧响应覆盖新状态。这个问题在基建或 model 基类里统一处理。
- 订阅、定时器、长连接都要有明确的创建者和释放点。

## 5. 跨模块通信

- 模块内部直接调用。
- 跨模块走公开接口，不引用其他模块内部的组件或 store。
- 通知"某件事已经发生"用事件；通知"某范围的数据变了"用失效消息，由读方决定是否刷新。
- 事件总线只做通知，不拿来实现请求-响应。
- 长任务用明确的状态表达进度：受理、处理中、完成、失败、超时。

## 6. 命名与代码形态

- 名称说明职责和领域含义，例如 `OrderTable`、`useWidgetData`、`toggleServerStatus`。
- 接口用 `I` 前缀。`Registry`、`Factory`、`Plugin` 这类角色后缀在有助于理解时使用。
- 动词表达意图，布尔值用 `is`/`has`/`can` 开头，事件名用过去式。
- 注释解释原因和不明显的约束。接口和扩展点要写清楚重复调用、副作用、出错后的状态。
- 代码按 Prettier 正常换行：一行一条语句，不用逗号表达式或分号把多条语句压成一行。

## 7. 技术栈

- React 函数组件加 Hooks，TypeScript strict，MobX（`makeObservable`、`flow`；组件用 `observer` 或项目的 `connect`），antd，Less Modules，react-intl，Vite，Vitest。具体版本以项目的 `package.json` 为准。
- 同一个关注点只用一套方案。新增依赖前，评估必要性、包体积和以后替换的成本。
- 颜色、间距、字号来自主题 token 或 Less 变量。业务组件不写内联样式，也不硬编码色值。

## 8. 写法对照

下面是同一个角色模型的两种写法，第二种在项目里真实出现过：

```ts
// 期望的写法：业务意图清楚，横切问题交给基类
export default class Role extends StarModel {
  constructor() {
    super(services);
  }
}

// 要避免的写法：每个方法手写代次、会话、参数白名单和正则校验，业务逻辑被淹没
@flow *list(params) {
  const request = ++this.versions.list, session = Authenticator.sessionVersion, owned = { ...params };
  this.data.list = [];this.data.roleReadError = undefined;
  try {
    if (Object.keys(owned).some(key => key !== 'name')) throw Error('角色目录只接受name条件');
    // ...
```

同理，不要另建 `features/*-candidate` 这样不接入路由、靠"显式注入"才能启用的平行实现。要改什么功能，就直接改正式的那份实现。

## 9. 验证

- 跑项目的 lint、类型检查、相关测试和构建。
- 改了页面，就启动 dev server，在浏览器里走通主路径和至少一条异常路径。做不到时在报告里写明。
- 测试的重点：model 的用例编排和失败路径、纯业务规则、注册表的注册、冲突与缺失、service 的 DTO 转换。快照测试只用于稳定的小型展示组件。

## 评审清单

1. 请求、状态、渲染是否各在自己的层？依赖是否向内？
2. 标准 CRUD 是否复用了基建？业务文件是否只写了差异部分？
3. 横切关注点是否在基建里解决，而不是散落在业务代码里？
4. 扩展是否通过契约和注册表？新增一种实现是否不用改核心？
5. 状态是否只有一个真相来源？缓存的失效由谁负责？订阅是否都会释放？
6. 有没有过度防御、平行实现或兼容门面？有没有为凑层数的空文件或纯转发代码？
7. 涉及中后台页面布局、表单或操作反馈时，按 [admin-spec.md](admin-spec.md) 检查相应交互。涉及视觉、可访问性或 UI 验收时，按 [ui.md](ui.md) 检查本次改动影响的部分。
