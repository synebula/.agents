# 个人业务词汇表

## 0. 使用方法

- 单一业务上下文用英文短名。TPM 巡检内用 `Task`、`Plan`，数据库用 `tasks`、`plans`，接口用 `/tasks`、`/plans`。
- 共享底座、跨项目接口及混合上下文的列表和通知用同格标出的跨域全称，例如 `InspectionTask`、`/inspection-tasks`，中文用“巡检任务”。同一模块内出现同名对象或动作时，也用全称区分。
- 名词的跨域全称默认由领域限定词加短名构成，如 `Task` → `InspectionTask`、`Usage` → `PeriodUsage`。表中明确列出的全称优先，如 `FaultCase`、`SampleRecord`、`AnnualEnergyPlan`，调用方不自行推导第二套名称。跨域动作用“动词 + 业务对象”，如 `acceptTask`。短名本身足以区分时，不另设全称。
- 短名与所用语言标准库或主框架的常用类型重名时，该语言的类型名用跨域全称；没有全称的加所属模块限定词。常见重名：TS DOM 的 `Element`、`Node`、`Comment`、`Notification`，JVM 的 `Thread`、`Module`、`Period`、`Map.Entry`、Spring Data `Page`。表名、接口路径和不受影响的语言仍用短名。
- 英文列只有一个名字时，各上下文通用。大小写和复数按第 1 节转换。新概念可先查第 5 节，存量写法见[现状不一致清单](../../proj/.agents/team/glossary/inconsistencies.md)。

## 1. 构词规范

新项目和存量项目统一采用以下规则。存量项目按[现状不一致清单](../../proj/.agents/team/glossary/inconsistencies.md)迁移；涉及持久化数据、事件和公开接口的，先定迁移方案并同步调用方，再改名。

| 规则 | 正例 | 反例 |
|---|---|---|
| DB 表用复数小写 snake_case，列用小写 snake_case。 | `tasks`、`task_id`、`inspection_tasks` | `inspection_task`、`Account` |
| Kotlin、Java、TS、Dart 类型用 PascalCase，字段用 lowerCamelCase，首字母缩写一律按普通单词处理，两个字母的也不例外。Go 按官方 initialisms 约定：首字母缩写整体同一大小写，导出名和词中全大写，非导出名以缩写开头时全小写。Python 按 PEP 8。 | `Task`、`taskId`、`OpcPoint`、`IoStream`（技术类型示例，不属业务白名单）、Go `TaskID`、Go `OPCPoint`、Go `opcPoint`（非导出） | `IAnnualPlan`、Kotlin `OPCPoint`、Kotlin `IOStream`、Go `TaskId`、Go `oPCPoint` |
| JSON 字段用 lowerCamelCase，HTTP 集合与动作路径用小写 kebab-case，集合路径用复数。 | `taskId`、`/tasks/{id}/submit`、`/work-orders` | `plan_id`、`/workorders`、`/tasks/{task}/commit` |
| 命令用动词，事件表达已发生的事实；状态值用小写 snake_case，动作的结果状态默认用其过去分词，例外在第 3 节写明。 | `approve`、`order_approved`、`in_progress` | `agree`（通过）、`IN_PROCESS`、`progress` |
| 界面对象、状态与按钮用规范中文，跨域文案保留领域限定。 | “工号”“已确认”“接收巡检任务” | 把工号标为“用户名”，把已确认标为“已完成” |
| 主键用 `id`，引用用 `对象Id`，外部或复合键用 `Key`；稳定编码用 `code`，单据号用 `no`，序列号用 `serialNo`。 | `orderId`、`businessKey`、`employeeCode`、`orderNo` | `storageKey`（仓库外键）、`orderCode`（单据号）、`sn` |
| 对象名称用 `name`，内容标题用 `title`，选项文字用 `label`，人员展示名用 `displayName`。 | `supplierName`、`threadTitle`、`optionLabel` | 把 `Tag.id` 标成“点位名称” |
| 互斥类型用 `type`，可维护分类用 `category`；生命周期用 `status`，完整实况用 `state`。 | `nodeType`、`materialCategory`、`orderStatus` | 同一节点字段混用 `kind/type`，请假生命周期用 `state` |
| 决定、判定与处置结果按职责用 `decision`、`verdict`、`disposition`。 | `approvalDecision`、`checkVerdict` | 同一个 `status` 兼存进度与验收结论 |
| 时刻用 `At`、日期用 `Date`、钟面时间用 `Time`；有效期用 `From/To`，原值加 `original`。 | `createdAt`、`entryDate`、`shiftStartTime`、`validFrom`、`originalDueAt` | `createTime`、`effectTime`、`sourceTs`（皆指时刻） |
| 执行人用动作过去式加 `By`，存执行主体标识，不再加 `Id`：用户执行时存用户 ID，系统自动执行时存可与用户区分的系统主体。职责引用用 `Id`，受派人用 `assigneeId`。 | `approvedBy`、`approverId`、`assigneeId` | `creator`、`createrKey`、`assignedTo`（存 ID 时） |
| 可计量数量用 `qty`、条数用 `count`、读数用 `value`；单位用 `unit`，时长注明单位。 | `receivedQty`、`lineCount`、`durationMinutes` | `soldCount`（可按单位计量时）、`duration`（单位不明） |
| 金额用 `amount`、单价用 `unitPrice`、费率用 `rate`，币种用 `currencyCode`。 | `totalAmount`、`taxRate`、`currencyCode` | `totalMoney`、`money`（金额）、`cost`（指用量时） |
| 开关用 `enabled`、可见性用 `hidden`，软删除和归档各用独立时刻。 | `enabled`、`hidden`、`deletedAt`、`archivedAt` | `availability`、`isActive`（启用开关） |
| 展示排序用 `sortOrder`，固定位置用 `ordinal`，流水用 `sequence`，审批级次用 `stage`。 | `sortOrder`、`lineOrdinal`、`auditSequence` | `order`、`DisplayOrder`（展示排序） |
| 描述用 `description`、附注用 `remark`、评论用 `comment`、办理意见用 `opinion`、原因用 `reason`、声明用 `statement`。 | `description`、`remark`、`reviewOpinion` | `desc`、`note`（附注）、`comment`（审批意见） |
| 单据用用途名，单据行用 `Line/lines`，独立条目用 `Item`，详情视图用 `Detail`。 | `OrderLine`、`lines`、`TaskItem` | `PurchaseOrderDetail`（单据行）、`LeaveInvoice` |
| 版本、修订、代次分别用 `version`、`revision`、`generation`；确需区分的边界类型用 `Input/View/Snapshot`。 | `editVersion`、`revision`、`TaskView` | `rev`、`IPlanExecution` |
| 业务缩写采用封闭白名单，分两类：首字母缩写 `Id`、`Bom`、`Wbs`、`Ar`、`Ap`、`Xp`、`Opc`、`Ghg` 在 Go 中按 initialisms 约定大写；截短词 `Org`、`Dept`、`No`、`Qty`、`Doc` 在所有语言中都按普通单词书写。 | `OrgUnitId`、`receivedQty`、Go `OrgUnitID`、Go `BOMLineID`、Go `ReceivedQty`、Go `BatchNo` | `Organ`、`Req`、`Desc`、`Rev`、`Sn`、`Ts`、`Amt`、`Usr`、Go `ReceivedQTY`、Go `BatchNO` |

白名单约束新造业务标识。收录标准：业内通行、在本表内只有一种含义、能明显缩短名称或本身就是行业标准叫法。未列入的缩写一律写全称。既有技术标准和协议名按原有拼写使用，如 `XMLHttpRequest`、`OPC UA`。

## 2. 通用基础概念

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 组织 | `Org` | 有治理边界和成员的机构。 | Organization、Organ、Group |
| 组织节点 | `OrgUnit` | 组织树中可承载人员与职责的单元。 | OrganizationUnit、Group |
| 部门 | `Dept` | 承担专业或管理职责的组织节点。 | Department、Organ |
| 岗位 | `Position` | 组织内定义的一组任职职责。 | Post、Role |
| 人员 | `Person` | 有业务身份的自然人。 | User、Employee（泛称时） |
| 员工 | `Employee` | 与组织存在雇用关系的人员。 | User、Account |
| 工号 | `EmployeeCode` | 组织为员工登记的稳定业务编码。 | Username、EmployeeNo |
| 用户 | `User` | 以自身身份使用业务系统的参与者。 | Person、Employee |
| 登录账号 | `Account`（跨域 `LoginAccount`） | 用于认证并关联用户的账号。 | User、账户（财务语境） |
| 用户名 | `Username` | 用于登录的账号名称。 | name、工号（兼作登录时） |
| 组织成员 | `Member`（跨域 `OrgMember`） | 加入某个组织节点的用户。 | GroupUser |
| 租户 | `Tenant` | 具有独立数据隔离边界的业务单位。 | 厂区、平台租户 |
| 工作域 | `Scope`（跨域 `WorkScope`） | 可选为当前授权环境的授权树节点。 | 数据范围 |
| 数据范围 | `DataScope` | 一次访问可查看或操作的数据边界。 | 工作域、权限规则 |
| 数据权限规则 | `DataRule`（跨域 `DataPermissionRule`） | 计算数据访问条件的规则。 | DataScope |
| 角色 | `Role` | 用于计算权限的可授予职责集合。 | 岗位、权限码 |
| 角色授权 | `RoleGrant` | 向主体授予角色并限定范围的关系。 | Permission |
| 权限 | `Permission` | 对资源执行指定操作的权利。 | 角色、菜单 |
| 权限码 | `PermissionCode` | 稳定标识某项权限的编码。 | Permission（指编码时） |
| 授权主体 | `Principal` | 其身份和属性用于判定权限的主体。 | User（泛称时） |
| 登录会话 | `Session`（跨域 `LoginSession`） | 认证后持续有效的访问上下文。 | 协作线程、模型对话 |
| 业务模块 | `Module` | 提供一组相关业务能力的单元。 | App、服务 |
| 菜单项 | `MenuItem` | 导航树中的分组、入口或链接。 | 页面资源 |
| 页面资源 | `Page`（跨域 `PageResource`） | 可单独登记和授权的业务页面。 | 菜单项 |
| 页面元素 | `Element`（跨域 `PageElement`） | 页面中可单独登记或授权的控件。 | 菜单项 |
| 数据字典 | `Dictionary`（跨域 `DataDictionary`） | 维护业务选项值和显示名称的目录。 | 参考数据（泛称时） |
| 字典项 | `Entry`（跨域 `DictionaryEntry`） | 字典里的单个选项值及其显示名。 | 字典 |
| 业务编码规则 | `CodeRule` | 约定业务编码的格式和取号方式。 | SerialCode（指规则时） |
| 审计事件 | `AuditEvent` | 可追溯的操作者、业务动作及结果。 | 通用日志 |
| 附件 | `Attachment` | 附在业务记录或消息上的文件。 | 图片、任意文件 |
| 单据 | `Doc` | 承载业务事项的正式记录。 | Document、Invoice（泛称） |
| 单据行 | `Line`（跨域 `DocLine`） | 单据中可逐行计量或办理的记录。 | Detail、Item（指单据行时） |
| 标签 | `Tag` | 附在业务对象上供分类或筛选的标识。 | Label、OPC 采集点 |
| 消息 | `Message` | 一条对话或业务沟通内容。 | 线程、通知（泛称时） |
| 通知 | `Notification` | 送给指定接收人的业务提醒。 | 发送结果、站内信（泛称时） |
| 待办 | `Todo` | 某人接下来应办理的事项。 | 领域任务、工单 |
| 班次 | `Shift` | 按时间与职责划分的工作时段。 | 排班、班组 |
| 排班 | `ShiftAssignment` | 人员在指定日期或有效日期区间内承担某班次的安排。 | 班次、考勤计划 |
| 区域 | `Area` | 用于管理、归属或统计的空间分区。 | Location、点位 |
| 商品 | `Product` | 可销售或兑换的商品主数据。 | 物资型号、SKU |
| 统计口径 | `Basis`（跨域 `ReportingBasis`） | 统计的对象、范围、期间和纳入规则。 | Caliber、指标 |
| 分析维度 | `Dimension` | 对数据进行分组或筛选的观察轴。 | 维度成员、指标 |
| 分析指标 | `Metric` | 用于衡量业务现象的量及算法。 | 维度、口径 |
| 报表模板 | `ReportTemplate` | 约定报表内容、指标和结构的模板。 | 报表实例 |
| 报表实例 | `Report` | 按给定范围和期间生成的一份报表。 | ReportOutput、模板 |
| 报表订阅 | `Subscription`（跨域 `ReportSubscription`） | 约定定期投递某类报表的安排。 | 投递记录 |

## 3. 通用状态与动作

### 状态

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 草稿 | `draft` | 事项仍可编辑，正在准备。 | pending_submission |
| 待提交 | `pending_submission` | 资料已就绪，等待正式提交。 | draft、pending |
| 已提交 | `submitted` | 发起人已正式送交事项。 | in_review |
| 待审核 | `pending_review` | 材料已就绪，等待审核开始。 | in_review |
| 审核中 | `in_review` | 材料核对已开始，尚待结论。 | pending_review |
| 待审批 | `pending_approval` | 事项已送达，等待有权人办理。 | pending_review |
| 审批中 | `in_approval` | 有权人已经开始办理，尚待决定。 | in_review |
| 已通过 | `approved` | 办理人已给出肯定结论。 | agree、completed |
| 已驳回 | `rejected` | 办理人已给出否决结论。 | returned、拒收 |
| 已退回 | `returned` | 已交回前序人员补正或重办。 | rejected、withdrawn |
| 已撤回 | `withdrawn` | 原送交人已收回提交。 | cancelled、returned |
| 已确认 | `confirmed` | 业务事实经核实并正式成立。 | completed、approved |
| 已发布 | `published` | 指定版本已对适用对象开放。 | enabled、issued |
| 已作废 | `voided` | 已有凭据被声明失效，并保留轨迹。 | void、cancelled、closed |
| 已关闭 | `closed` | 当前办理入口已关闭。 | voided、archived |
| 已结案 | `resolved` | 事项已有处置结论，办理结束。 | settled、archived |
| 待处理 | `pending` | 工作已就绪，等待执行。 | queued、pending_review |
| 已排队 | `queued` | 工作已进入执行队列。 | pending |
| 进行中 | `in_progress` | 业务办理已开始，尚未完成。 | progress、in_process |
| 运行中 | `running` | 服务、计划或执行实例正在运行。 | in_progress（人工事项） |
| 已完成 | `completed` | 约定工作已经做完。 | approved、confirmed、finished |
| 已取消 | `cancelled` | 安排或执行已被主动取消。 | voided、closed、canceled |
| 已过期 | `expired` | 原资格或待执行机会已失效。 | failed、逾期 |
| 失败 | `failed` | 已尝试执行，结果未达预期。 | expired、rejected |
| 已暂停 | `suspended` | 办理临时停止，可继续。 | disabled、terminated |
| 已终止 | `terminated` | 执行已提前结束，原流程不再继续。 | suspended、completed |
| 已启用 | `enabled` | 配置或功能已可供使用。 | active（指活跃时） |
| 已停用 | `disabled` | 配置或功能暂不可供使用。 | inactive（指不活跃时） |
| 已归档 | `archived` | 事项或材料已转入保留管理。 | resolved、deleted |
| 已删除 | `deleted` | 记录已从常规工作集合移除。 | archived、voided |

逾期是派生事实，不作为状态值。各业务规则须写明以哪个时刻考核，以及截止时刻当时是否算逾期：
- 逾期未完成 `overdue`：到统计时点仍未完成且已过截止时刻 `dueAt`。
- 逾期完成 `completedLate`：以完成时刻考核的业务（如工单关闭），完成时刻晚于截止时刻。
- 迟交 `submittedLate`：以提交时刻考核的业务（如巡检签署），提交时刻晚于截止时刻；提交后的审批时间不影响判定。

按原截止统计时加 `original` 前缀，如 `originalOverdue`。避免把逾期写成 `expired`。

### 动作与决定

审批是名词 `Approval`，结论动作用 `approve` 或 `reject`。退回动作用 `sendBack`（`return` 是多数语言的关键字），其结果状态为 `returned`。作废的词根仍用 `void`，HTTP 动作为 `/void`；`void` 在 Java、Dart 中是保留字，方法名带业务对象，如 `voidSupplierPayment`。

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 提交 | `submit` | 把已准备事项送交后续办理。 | commit、save |
| 撤回 | `withdraw` | 由送交人收回先前的提交。 | cancel、sendBack |
| 审核 | `review` | 按规则核对材料或业务事实。 | audit、approve |
| 审批 | `Approval` | 有权人员决定申请能否生效的过程。 | review、complete |
| 通过 | `approve` | 给出正面审核或审批结论。 | agree、confirm |
| 驳回 | `reject` | 给出否定审核或审批结论。 | decline、sendBack |
| 退回 | `sendBack` | 把事项交回前序人员补正或重办。 | return、reject、withdraw |
| 派发 | `dispatch` | 把工作送到人员、队列或办理范围。 | assign |
| 指派 | `assign` | 为工作指定责任人。 | dispatch、claim |
| 改派 | `reassign` | 由派工方更换原先指派的责任人。 | transfer |
| 转办 | `transfer` | 将事项交由目标人作为当前办理人，不建立委托关系。 | reassign、delegate |
| 委托 | `delegate` | 指定代办人办理，同时保留委托人与代办人的委托关系。 | transfer、assign |
| 领取 | `claim` | 候选人主动取得尚未归属的办理权。 | accept、ack、认领 |
| 取消领取 | `unclaim` | 解除当前指派，使事项恢复为可领取。 | withdraw、decline |
| 接收 | `accept`（跨域 `acceptTask`） | 被指派者确认承担派给自己的工作。 | claim、verify、验收 |
| 拒收 | `decline`（跨域 `declineTask`） | 被指派者明确拒绝承接工作。 | reject、驳回 |
| 验收 | `verify`（跨域 `verifyDelivery`） | 按交付标准核验结果并给出结论。 | accept、inspect、接收 |
| 确认 | `confirm` | 核实事实并使其正式成立。 | approve、acknowledge |
| 知悉 | `acknowledge` | 表示已注意到报警、消息或通知。 | claim、approve |
| 签署 | `sign` | 对确定的业务内容作出正式声明。 | submit、confirm |
| 发布 | `publish` | 使版本对适用对象开放。 | activate、issue |
| 暂停 | `suspend` | 临时中断办理或执行。 | disable、terminate |
| 继续 | `resume` | 从暂停处接续办理或执行。 | restore、reopen |
| 启用 | `enable` | 使配置或功能可供日常使用。 | publish、unarchive |
| 停用 | `disable` | 停止新业务使用配置或功能。 | archive、retire |
| 关闭 | `close` | 结束当前办理入口并保留已发生事实。 | cancel、void、resolve |
| 重开 | `reopen` | 让已关闭或已结案事项重新办理。 | restore、resume |
| 作废 | `void` | 宣告已有凭据失效并保留轨迹。 | cancel、close |
| 取消 | `cancel` | 终止尚未履行或无须继续的安排。 | void、close、withdraw |
| 完成 | `complete` | 将已做完的工作登记为完成。 | approve、confirm、finish |
| 归档 | `archive` | 将事项或材料转入保留管理。 | resolve、delete |
| 取消归档 | `unarchive` | 将已归档事项转回常规可见范围。 | restore、reopen |
| 恢复 | `restore` | 还原已移除但仍保留的记录。 | resume、unarchive |
| 结案 | `resolve` | 确认处置结论并结束本次办理。 | settle、archive、close |
| 结算 | `settle` | 确定应收、应付或应扣的最终数额。 | resolve、reconcile |
| 核销 | `reconcile` | 将实收实付或抵扣匹配到未结余额。 | settle、reverse、对账 |
| 冲销 | `reverse` | 用相反记录抵消已登记的业务效果。 | void、delete、refund |
| 退款 | `refund` | 向原支付方退还款项或等价积分。 | reverse、cancel |

## 4. 领域词汇

### 4.1 设备、巡检与维修

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 厂区 | `Site`（跨域 `PlantSite`） | 工厂设备和设施所在的运营地点。 | Tenant、区域 |
| 设备 | `Equipment` | 具有独立身份的物理设备。 | Asset（泛称时）、计量点 |
| 设备模板 | `Template`（跨域 `EquipmentTemplate`） | 按设备类别规定档案字段的模板。 | 巡检计划、设备档案 |
| 巡检点位 | `Point`（跨域 `InspectionPoint`） | 现场检查或测量的稳定位置。 | 计量点、OPC 采集点 |
| 设备检查项 | `Check`（跨域 `EquipmentCheck`） | 规定如何检查设备或点位的主数据项。 | 任务检查项、点位 |
| 作业指导 | `WorkInstruction` | 用于指导现场执行的步骤和要求。 | 备注、检查结果 |
| 设备识别标签 | `Label`（跨域 `EquipmentLabel`） | 现场用于识别设备或点位的标识。 | Tag、二维码（泛称） |
| 巡检计划 | `Plan`（跨域 `InspectionPlan`） | 约定巡检内容、频次和执行窗口。 | 巡检任务、执行计划 |
| 巡检任务 | `Task`（跨域 `InspectionTask`） | 可签署和审核的一次巡检办理事项。 | 工单、TaskOrder、工作包 |
| 任务检查项 | `TaskItem`（跨域 `InspectionTaskItem`） | 在巡检任务中实际要检查的一项。 | 点位、设备检查项 |
| 巡检观察 | `Observation`（跨域 `InspectionObservation`） | 一次现场采集的结果及证据。 | 任务检查项、整单记录 |
| 故障案例 | `Fault`（跨域 `FaultCase`） | 一次实际故障及其处置的业务记录。 | 报警、维修工单 |
| 设备工单 | `WorkOrder`（跨域 `MaintenanceWorkOrder`） | 承载设备维修或保养及验收的工单，类型字段 `workOrderType` 取 `corrective`（维修工单）或 `preventive`（保养工单）。 | 商品返修工单、巡检任务、报警工单 |
| 维修措施 | `RepairAction` | 为修复故障采取的动作和结果。 | 维修工单 |
| 维修验收 | `Verification`（跨域 `RepairVerification`） | 核验维修结果并给出的独立决定。 | Acceptance、接收任务、关闭工单 |
| 业务档案 | `ArchiveDoc` | 为追溯保留的正式业务材料。 | 结案、采集历史 |
| 设备保养计划 | `MaintenancePlan` | 为设备预先安排保养内容和时间的计划。 | 维护计划、巡检计划、设备工单 |
| 备件 | `SparePart` | 为设备维修和保养准备的可替换零部件。 | 普通库存商品 |

### 4.2 能源与采集

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 计量点 | `MeterPoint` | 标识一种能源读数或计算值的点。 | Tag、仪表、巡检点位 |
| 仪表 | `Meter` | 产生计量示值的物理器具。 | 计量点、设备（泛称） |
| 虚拟计量点 | `VirtualPoint`（跨域 `VirtualMeterPoint`） | 通过公式生成读数的计量点。 | 虚拟表、物理仪表 |
| 累计示值 | `Reading`（跨域 `CumulativeReading`） | 累计仪表在某一时刻的读数。 | 累计用量、瞬时值 |
| 瞬时值 | `InstantValue` | 采样时刻观测到的数值。 | 期间用量、累计示值 |
| 计量统计范围 | `MeterScope` | 指定能源及参与统计的计量点。 | MeteringCaliber、仪表计量配置 |
| 仪表计量配置 | `MeterProfile` | 计量点引用的单位、精度和公式配置。 | Caliber、统计口径 |
| 表计事件 | `MeterEvent` | 涉及示值衔接的换表或复位等事实。 | 示值偏移、采样记录 |
| 示值偏移 | `Offset`（跨域 `ReadingOffset`） | 从指定时刻起应用到示值的偏移量。 | 换表事件、点位偏移 |
| 期间用量 | `Usage`（跨域 `PeriodUsage`） | 指定期间内实际使用的能源量。 | 累计示值、cost |
| 采集源 | `Source`（跨域 `DataSource`） | 向采集系统提供样本的外部端点。 | 计量点 |
| 采集任务 | `IngestTask` | 按指定周期从指定采集源采集一组点位的任务配置，不含运行状态。 | CollectTask、SamplingJob、聚合任务 |
| 采样记录 | `Sample`（跨域 `SampleRecord`） | 一点在某时刻的采样值及元数据。 | 采集点、点位快照 |
| 采样质量 | `SampleQuality` | 标明一条采样值的可信程度。 | 设备状态、采集状态 |
| OPC 采集点 | `OpcPoint` | 经配置订阅或保存的 OPC 信号点。 | Tag、计量点、OPC 节点 |
| OPC 节点 | `OpcNode` | OPC 地址空间中可发现的节点。 | 采集点 |
| 能源介质 | `EnergyType` | 参与计量的电、气、汽等能源种类。 | MeterType、测量定义 |
| 测量定义 | `Measure`（跨域 `MeasureDefinition`） | 规定测量量的种类、名称和单位。 | 能源介质、表种 |
| 拓扑节点 | `TopologyNode` | 用于组织计量或用能关系的树节点。 | 维度成员、计量点 |
| 计划产量 | `PlannedOutput` | 指定期间和范围拟达到的产量。 | 实绩、planQty |
| 实际产量 | `Output`（跨域 `ActualOutput`） | 指定期间和范围实际生产的数量。 | PlannedOutput、StuffRecord |
| 单耗 | `UnitUsage`（跨域 `EnergyUnitUsage`） | 单位实际产量对应的同期能耗，分母固定为实际产量。 | 能耗强度、单位产值能耗 |
| 能耗强度 | `EnergyIntensity` | 能耗与指定活动量的比值。 | 单耗（泛称时） |
| 年度用能计划 | `AnnualPlan`（跨域 `AnnualEnergyPlan`） | 按年度约定用量、费用或单耗目标。 | 年度目标（指整份计划时） |
| 能源单价 | `UnitPrice`（跨域 `EnergyUnitPrice`） | 每计量单位能源对应的价格。 | 成本、总额 |
| 费率日历 | `TariffCalendar` | 按日期和时段匹配适用费率的规则。 | 能源单价 |
| 能源账单 | `Bill`（跨域 `EnergyBill`） | 记录结算期间能源费用的单据。 | Invoice、报表 |
| 能源基准 | `Baseline`（跨域 `EnergyBaseline`） | 用于比较实测表现的预期用能水平。 | 用能计划 |
| 折标煤系数 | `CoalFactor`（跨域 `CoalEquivalentFactor`） | 把能源实物量折为标准煤当量的系数。 | 碳排放因子 |
| 碳排放因子 | `EmissionFactor` | 把活动量换算成碳排放量的系数。 | 折标煤系数 |
| 报警规则 | `AlarmRule` | 约定触发报警的监测条件。 | 报警记录 |
| 报警记录 | `Alarm` | 一次监测报警已触发的事实。 | 故障案例、报警工单 |
| 报警处置 | `AlarmHandling` | 对一次报警进行领取、处理和关闭。 | Incident、报警记录 |
| 报警工单 | `WorkOrder`（跨域 `AlarmWorkOrder`） | 跟进报警处理的独立工单。 | 设备工单、报警记录 |

### 4.3 采购、销售与仓储

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 客户 | `Customer` | 购买商品或服务的交易方。 | Account、联系人 |
| 供应商 | `Supplier` | 向采购方提供商品或服务的交易方。 | PurchaseSupplier |
| 物资类别 | `MaterialCategory` | 归类采购或库存物资的目录类别。 | 物资型号、商品 |
| 物资型号 | `MaterialModel` | 区分物资规格或型号的档案。 | 物资类别、SKU |
| 仓库 | `Warehouse` | 用于存放并管理库存的地点。 | Storage（指仓库时）、库位 |
| 库存记录 | `Stock`（跨域 `StockRecord`） | 某仓库某货品的库存数量与状态。 | WarehouseMaterial、库存交易 |
| 库存批次 | `StockBatch` | 某仓库某货品按批号分别追踪数量和状态的库存记录，编号用 `batchNo`。 | Lot、生产批次、检验批 |
| 安全库存 | `SafetyStock` | 为应对供需波动设定的库存阈值。 | — |
| 组合商品组件 | `BundlePart` | 构成组合商品的一种商品及其数量。 | BOMComponent |
| 请购单 | `Requisition` | 组织内部提出采购需求的单据。 | PurchaseApply、采购订单 |
| 请购单行 | `RequisitionLine` | 请购单中一种所需物资及数量。 | PurchaseApplyDetail |
| 采购询价 | `Inquiry`（跨域 `PurchaseInquiry`） | 就所需物资向供应商询问价格。 | 报价 |
| 采购订单 | `Order`（跨域 `PurchaseOrder`） | 向供应商订购商品或物资的订单。 | 请购单、销售订单 |
| 采购订单行 | `OrderLine`（跨域 `PurchaseOrderLine`） | 采购订单中的物资、数量及价格。 | PurchaseLine、PurchaseOrderDetail、items |
| 采购收货 | `Receipt`（跨域 `GoodsReceipt`） | 实际收到采购货物的品项和数量。 | 收款、验收、入库 |
| 入库单 | `Inbound`（跨域 `StockInbound`） | 记录物资进入仓库的单据。 | WarehouseInInvoice、收货 |
| 出库单 | `Outbound`（跨域 `StockOutbound`） | 记录物资离开仓库的单据。 | WarehouseOutInvoice |
| 调拨单 | `Transfer`（跨域 `StockTransfer`） | 记录物资在库存地点间转移的单据。 | WarehouseMoveInvoice |
| 销售订单 | `Order`（跨域 `SalesOrder`） | 记录与客户约定销售及履约的订单。 | 采购订单 |
| 销售订单行 | `OrderLine`（跨域 `SalesOrderLine`） | 销售订单中的商品、数量及履约进度。 | OrderItem |
| 售后申请 | `AfterSalesRequest` | 客户就已发生销售提出的处理请求。 | AfterSaleOrder、退款 |
| 商品返修工单 | `RepairWorkOrder` | 跟踪待修库存商品的维修及修后处置的工单，可关联售后申请。 | 设备工单、售后申请 |
| 运单号 | `TrackingNo` | 承运方分配的货件追踪编号。 | 订单号、运单（指编号时） |

### 4.4 财务

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 发票 | `Invoice` | 记录收票、开票及税额的财税票据。 | 仓储单据、请假单 |
| 开票申请 | `InvoiceRequest` | 就一笔交易提出的开票请求。 | InvoiceApplication、发票 |
| 发票抬头 | `InvoiceTitle` | 发票列示的购买方名称。沿用开票接口惯用名，是 `title` 构词规则的例外。 | Title（裸称） |
| 收款记录 | `Receipt`（跨域 `PaymentReceipt`） | 登记某笔销售交易的实际收款及其金额与时间。 | 应收账款、采购收货、对公款项 |
| 对公款项 | `FundsEntry` | 按银行到账或支出登记的一笔对公资金，可收可付，不限业务来源。 | PublicMoney、收款记录、供应商付款 |
| 供应商付款 | `SupplierPayment` | 跟踪某项采购向供应商申请付款、实际支付及核销进度的记录；申请额用 `amount`，实付额用 `paidAmount`。 | 收款记录、对公款项 |
| 款票匹配 | `Allocation`（跨域 `InvoiceAllocation`） | 登记款项分配给指定发票的金额。 | PublicAccounting、总账核算 |
| 费用申请 | `ExpenseRequest` | 提交待批准的支出需求。 | ExpenseApply、报销单 |
| 报销单 | `Reimbursement` | 为已发生的可报销费用请求付款。 | ExpenseBill、费用申请 |
| 借款单 | `Loan`（跨域 `LoanDoc`） | 记录借款金额及冲抵进度的单据。 | LoanBill、报销单 |
| 杂项支出 | `OtherExpense` | 独立于特定订单流程登记的支出。 | ExpenseApply、报销单 |
| 售后退款 | `SalesRefund` | 因售后向客户退回的已收款项。 | 冲销、积分退款 |

### 4.5 人事

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 考勤计划 | `AttendancePlan` | 约定员工何时应出勤的安排。 | 考勤记录、排班表 |
| 考勤记录 | `Attendance` | 登记员工实际签到、签退或出勤情况。 | AttendanceInfo、考勤报告 |
| 考勤报告 | `AttendanceReport` | 汇总指定范围和期间的出勤情况。 | 考勤记录 |
| 请假单 | `LeaveRequest` | 员工申请在指定时段缺勤的单据。 | LeaveInvoice、考勤记录 |
| 员工薪资 | `Salary` | 由基本薪资、岗位薪资或补贴构成。 | 工资单、薪资报告 |
| 薪资报告 | `SalaryReport` | 汇总员工或组织的薪资核算结果。 | 员工薪资 |
| 员工入职记录 | `Hire`（跨域 `EmployeeHire`） | 登记员工入职或转正日期的记录。 | 整套入职办理 |
| 员工离职记录 | `Departure`（跨域 `EmployeeDeparture`） | 登记员工离职及交接责任人的记录。 | EmployeeResign、离职交接 |

### 4.6 工作流与审批

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 流程定义 | `Definition`（跨域 `WorkflowDefinition`） | 约定一类流程的节点、连线和版本。 | ProcessView、流程实例 |
| 流程实例 | `Instance`（跨域 `WorkflowInstance`） | 依据某个流程定义启动的一次运行。 | 流程定义、审批任务 |
| 流程节点 | `Node`（跨域 `WorkflowNode`） | 流程定义中的一个步骤。 | 审批任务 |
| 流转连线 | `Transition` | 约定节点之间的流转路径及条件。 | Edge、节点 |
| 流程工作项 | `WorkItem` | 供办理人查询的流程待办或已办项。 | Task、流程实例 |
| 审批任务 | `Task`（跨域 `ApprovalTask`） | 在运行中需由人员作出审批结论的事项。 | 流程节点、TaskView |
| 审批意见 | `Opinion`（跨域 `ApprovalOpinion`） | 作出审批决定时给出的意见。 | Comment、审批结论 |
| 办理人 | `Assignee` | 对事项负有当前办理责任的人。 | 操作人、候选人 |
| 候选人 | `Candidate` | 按任务规则具备办理资格的人，资格可按人员、角色、岗位或组织节点给出。 | 办理人、受派人 |

### 4.7 任务激励

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 激励任务计划 | `Plan`（跨域 `IncentiveTaskPlan`） | 定期生成激励任务的计划。 | 巡检计划 |
| 激励任务 | `Task`（跨域 `IncentiveTask`） | 可执行、可评价并可获奖励的事项。 | 巡检任务、Agent 子任务 |
| 激励任务评价 | `Evaluation`（跨域 `IncentiveTaskEvaluation`） | 对激励任务完成情况的评价。 | 审批意见 |
| 成长等级 | `Level`（跨域 `GrowthLevel`） | 由经验积累决定的用户阶段。 | 荣誉等级 |
| 经验值 | `Xp` | 用于衡量成长进度的经验数值。 | 用户积分 |
| 等级头衔 | `LevelTitle` | 随成长等级显示的称号文字。 | Title、荣誉称号 |
| 荣誉 | `Honor` | 达成条件后解锁的称号或徽章。 | 等级、积分 |
| 荣誉等级 | `HonorLevel` | 荣誉系列中具有自身条件的等级。 | 成长等级 |
| 荣誉称号 | `HonorTitle` | 可解锁并佩戴的一类荣誉。 | 等级头衔、岗位 |
| 荣誉徽章 | `Badge`（跨域 `HonorBadge`） | 可解锁并展示的一类荣誉。 | 荣誉称号 |
| 用户积分 | `Points`（跨域 `UserPoints`） | 可积累、冻结或用于兑换的积分。 | 经验值、奖励积分 |
| 奖励积分 | `RewardPoints` | 为激励行为预先约定的积分。 | 经验值、积分余额 |
| 积分兑换订单 | `Order`（跨域 `RedemptionOrder`） | 记录积分兑换及履约安排的订单。 | 销售订单 |

### 4.8 Agent 协作

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 工作台项目 | `Project`（跨域 `WorkspaceProject`） | 按工作空间组织线程及配置的项目。 | 项目计划、业务项目 |
| 协作线程 | `Thread` | 持续组织一次协作对话及上下文的对象。 | 登录会话、消息、运行 |
| Agent 运行 | `Run`（跨域 `AgentRun`） | 由应用发起的一次 Agent 执行。 | 提供方回合、线程 |
| 提供方回合 | `Turn`（跨域 `ProviderTurn`） | 提供方会话中的一次执行交互。 | Agent 运行 |
| Agent 执行计划 | `Plan`（跨域 `AgentPlan`） | 为一次 Agent 执行约定的步骤。 | 巡检计划、激励任务计划 |
| Agent 子任务 | `Subtask`（跨域 `AgentSubtask`） | 可由下级 Agent 独立执行的工作。 | NativeChildWork、激励任务 |
| 提供方实例 | `Provider`（跨域 `ProviderInstance`） | 实际为运行提供模型和会话能力的实例。 | 供应商、模型配置 |
| 提示词模板 | `PromptTemplate` | 有适用范围和版本的可复用提示内容。 | 提示词版本、执行计划 |
| 工作树 | `Worktree` | 关联版本引用的独立工作目录。 | 工作台项目、运行环境 |
| 工作检查点 | `Checkpoint` | 可用于恢复工作状态的历史记录点。 | 巡检点位 |

## 5. 储备词汇

### 协作与组织人事

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 评论 | `Comment` | 附在业务对象或消息上的讨论性留言。 | 审批意见、附注 |
| 收藏 | `Bookmark` | 用户为日后快速访问保留的引用。 | 标签 |
| 业务日历 | `Calendar`（跨域 `BusinessCalendar`） | 按日期展示业务事件与期限的视图。 | 费率日历 |
| 协作提及 | `Mention` | 在消息中明确提醒某人的标记。 | 通知（指送达消息时） |
| 班组 | `Crew` | 共同承担生产、运维或服务的人员组。 | 班次、部门 |
| 用工合同 | `EmploymentContract` | 约定组织与员工权利义务的合同。 | 工作任务 |
| 继任计划 | `SuccessionPlan` | 为关键岗位安排潜在接任人及培养。 | 人员替班 |
| 人员技能矩阵 | `SkillMatrix` | 呈现人员掌握的技能及熟练度。 | 岗位职责 |

### 客户关系、合同与项目

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 线索 | `Lead` | 有待甄别的潜在客户或销售需求。 | 商机、联系人 |
| 商机 | `Opportunity` | 可跟进且有预期成交目标的销售机会。 | 线索、销售订单 |
| 联系人 | `Contact` | 作为个人或组织沟通窗口的人员。 | 客户、用户 |
| 合同 | `Contract` | 各方共同认可并约定权利义务的协议。 | 订单 |
| 合同条款 | `Clause`（跨域 `ContractClause`） | 合同中单独约定的一项条件或义务。 | 合同变更 |
| 合同变更协议 | `Amendment`（跨域 `ContractAmendment`） | 记录双方对原合同约定的变更。 | 合同条款 |
| 合同履约义务 | `Obligation`（跨域 `ContractObligation`） | 合同一方应按约履行的承诺。 | 任务步骤 |
| 业务项目 | `Project`（跨域 `BusinessProject`） | 为实现明确业务目标、在有限期间内组织的一次性工作。 | 工作台项目 |
| 里程碑 | `Milestone` | 标志项目达到关键结果的节点。 | 工作项、流程节点 |
| 交付物 | `Deliverable` | 约定交给接收方的工作成果。 | 工作项 |
| 工作分解结构 | `Wbs` | 按可交付成果分解项目范围的层级。 | 里程碑、项目计划 |
| 项目变更请求 | `ChangeRequest`（跨域 `ProjectChangeRequest`） | 请求调整项目范围、进度或成本。 | 合同变更 |

### 销售、采购与仓储物流

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 销售报价单 | `Quote`（跨域 `SalesQuote`） | 向客户提出待接受的销售条件。 | 销售订单 |
| 采购框架协议 | `FrameworkAgreement`（跨域 `PurchaseFrameworkAgreement`） | 约定后续多笔采购可沿用的条件。 | 采购订单 |
| 采购到货预约 | `Appointment`（跨域 `InboundAppointment`） | 给预计到仓的货物预留收货资源。 | 采购收货 |
| 库位 | `Bin`（跨域 `StorageBin`） | 仓库内可独立识别的存货位置。 | 仓库、库存记录 |
| 盘点单 | `Stocktake` | 记录实盘数量与账面差异的单据。 | 库存记录 |
| 拣货任务 | `PickTask` | 要求从指定库位取出货品的作业。 | 出库单 |
| 运输委托单 | `TransportOrder` | 委托承运方按约定运送货件的单据。 | 出库单、运单号 |

### 生产制造与质量

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 工艺路线 | `Routing` | 约定制造产品的工序顺序及资源。 | 出货路线 |
| 工序 | `Operation`（跨域 `RoutingOperation`） | 工艺路线中独立执行的加工步骤。 | 流程节点 |
| 生产物料清单 | `Bom` | 制造产品所需物料及数量的层级清单。 | 组合商品组件 |
| 生产工单 | `WorkOrder`（跨域 `ProductionWorkOrder`） | 约定生产数量、工艺和期间的工单。 | 设备工单、报警工单 |
| 生产报工 | `Confirmation`（跨域 `ProductionConfirmation`） | 登记实际产出、用料或工时的业务记录。 | 计划产量、报表实例 |
| 生产批次 | `Batch`（跨域 `ProductionBatch`） | 同一可追溯生产条件下的产品集合。 | 库存批次 |
| 质量检验 | `QualityInspection` | 按质量标准检验物料、产品或过程。质量域中含 `Inspection` 的类型名用 `QualityInspection…`，裸 `Inspection…` 前缀留给巡检。 | Inspection（裸称）、维修验收、巡检任务 |
| 检验批 | `Lot`（跨域 `QualityInspectionLot`） | 作为一批共同检验的产品或物料。 | 生产批次（范围不同时）、库存批次 |
| 不合格品 | `NonconformingItem` | 判定未满足质量要求的物料或产品。 | 质量异常 |
| 不合格报告 | `NonconformanceReport` | 记录不合格事实、影响及处置的报告。 | 质量检验 |
| 纠正措施 | `CorrectiveAction` | 针对已发现问题的根因采取的措施。 | 临时处置、维修措施 |

### 设备资产、能源与碳

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 资产卡片 | `AssetCard` | 登记固定资产价值、归属及变动的档案。 | 设备、设备模板 |
| 折旧 | `Depreciation` | 在可用期间内分配资产可折旧金额。 | 摊销（无形资产语境） |
| 备件领用单 | `PartIssueDoc` | 记录为维修或保养领用的备件。 | 仓储出库单（泛称） |
| 仪表校准 | `Calibration`（跨域 `MeterCalibration`） | 用参考量确定仪表示值偏差。 | 换表、表计复位 |
| 仪表校准证书 | `CalibrationCertificate` | 记录校准条件、参考与结果的证书。 | 表计事件 |
| 组织碳盘查 | `GhgInventory` | 按组织边界和期间汇总温室气体排放。 | 排放因子 |
| 碳排放配额 | `Allowance`（跨域 `EmissionAllowance`） | 在规定制度和期间内允许排放的额度。 | 排放实绩 |
| 节能项目 | `EnergySavingProject` | 以降低用能并比较基准验证效果的项目。 | 年度用能计划 |

### 财务与报表分析

| 中文 | 英文 | 定义 | 避免 |
|---|---|---|---|
| 应收账款 | `Receivable`（跨域 `AccountsReceivable`） | 依据已发生交易有权收取的款项。`Ar` 只作字段前缀缩写。 | AR（作类型名）、收款记录、发票 |
| 应付账款 | `Payable`（跨域 `AccountsPayable`） | 依据已发生交易应付对方的款项。`Ap` 只作字段前缀缩写。 | AP（作类型名）、供应商付款、发票 |
| 对账单 | `Statement`（跨域 `AccountStatement`） | 与交易对方或银行核对一段期间往来明细和余额的单据。 | 核销、款票匹配（旧 Finance 界面曾称“对账单”） |
| 记账凭证 | `Voucher`（跨域 `JournalVoucher`） | 用来登记账簿并留存依据的凭证。 | 单据（泛称）、收款记录 |
| 会计科目 | `LedgerAccount` | 用于分类确认和汇总会计事项的科目。 | 费用分类 |
| 会计期间 | `Period`（跨域 `AccountingPeriod`） | 确认财务记录和编制财报的区间。 | 结算期限、账单期间 |
| 成本中心 | `CostCenter` | 用于归集成本责任的组织或业务单元。 | 部门（泛称） |
| 预算 | `Budget` | 按期间、责任和用途约定的金额限额。 | 实绩、年度用能计划 |
| 账龄 | `Aging` | 未结余额自计龄起点至统计日的时长。 | 账期、逾期天数 |
| 指标目录 | `MetricCatalog` | 集中登记指标、算法及责任人的目录。 | 分析维度、数据字典 |
| 数据血缘 | `DataLineage` | 数据来源、变换及产出间的可追溯关系。 | 统计口径 |
| 统计快照 | `ReportingSnapshot` | 固定某一时点的统计范围与结果。`Snapshot` 留作边界类型后缀。 | Snapshot（裸称）、实时查询、报表模板 |
