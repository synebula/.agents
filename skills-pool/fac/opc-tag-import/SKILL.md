---
name: opc-tag-import
description: "Import OPC UA point/tag lists (ns=2;s=* node ids, iFIX CSV exports, or iFMCS alarm xlsx) into the Data-Hub database (public.server and public.tag tables). Use when asked to: 导入点位/tag 到 Data-Hub 数据库, 注册 OPC server, 更新 tag 描述 desc, 导入报警点位, 处理 ns2 点位 txt、iFIX 导出的 CSV、或报警清单 xlsx。Do NOT use for EMS energy tags (use ems-tag-import instead)."
---

# Data-Hub OPC 点位与报警清单导入 (opc-tag-import)

将 OPC UA 扫描点位清单、iFIX CSV 描述或报警清单 Excel 导入 Data-Hub（或网关服务）PostgreSQL 的 `server` 和 `tag` 表。

> [!WARNING]
> **适用范围界定**：本 Skill 专用于 **Data-Hub / OPC 网关订阅库**（`tag` 表包含 `server`、`address`、`attributes` 等）。
> **严禁用于 EMS 能源管理库**（EMS 包含 `energy_type`、`location_tags`，请使用 `ems-tag-import`）。
> **除非要求进行 OPC UA 扫描，否则不需要进行扫描确认**

---

## 1. 数据库访问与执行模板

```bash
# 1. 容器内交互式 psql (标准库名通常为 data-hub，部分现场如 haitang 为 datahub)
ssh <target_host> "docker exec -it data-hub.db psql -U postgres -d <dbname>"

# 2. 管道化导入 SQL 文件 (推荐添加 -v ON_ERROR_STOP=1 确保出错立停)
ssh <target_host> "docker exec -i data-hub.db psql -U postgres -d <dbname> -v ON_ERROR_STOP=1" < import.sql
```

---

## 2. 表结构与关键字段规范

- **`server` 表**：
  - 核心字段：`id` (主键，手动指定)、`name`、`master_url`、`status` (置 1)、`user` (必填 `''`)、`password` (必填 `''`)、`desc`、`order`、`slave_url`。
- **`tag` 表**（与 `Tag.kt` 实体严格映射）：
  - 核心字段：`id` (varchar 主键)、`address` (NodeId 全路径)、`"desc"`、`server` (外键关联 server.id)、`status` (置 1)、`warning_level` (通常 NULL)、`"group"`、`"order"` (bigint)、`attributes` (jsonb，默认 `'{}'`)。
  - **SQL 转义注意**：PostgreSQL 中 `"desc"`、`"group"`、`"order"` 是保留关键字，SQL 语句必须加双引号。
  - **属性扩展**：推送模板变量（如 `${tag.事件通知代码}`、`${tag.子系统代码}`）从 `attributes` (jsonb) 中动态提取；未配置时回退到默认字段。

---

## 3. 两种数据来源口径约定

### 口径 A：OPC UA 扫描点位纯列表 (`ns2_tags.txt`)
适用于通过 `opcua-scan` 导出的纯点位清单：
- `tag.id`：去除了 `ns=2;s=` 前缀的点位全路径（天然唯一）。
- `tag.address`：完整 NodeId（如 `ns=2;s=通道.PLC.点位`）。
- `tag.desc`：初始与 `id` 一致；若有 iFIX CSV，后续按其描述列回填。

### 口径 B：报警清单表格 (`.xlsx`)
适用于业务部门提供的报警设定清单（如 iFMCS 报警清单）：
- `tag.id`：事件通知代码（短名/位号）。
- `tag.address`：`ns=2;s=` + 完整层级全路径。若 Excel 中仅有短位号，必须通过 `--opc-tags` 对比真实扫描结果补齐通道与 PLC 前缀。
- `tag."group"`：警报代码（如 `A1B-iFMCS-GCS-001`）。
- `tag.desc`：中文警报描述。
- `tag.attributes`：包含 `{"子系统代码": "..."}` 等上下文 jsonb。

---

## 4. 标准执行流程

### 步骤 1：点位清单导入 (`import_tags.py`)
```bash
# 生成注册 Server 与批量 Tag 的 SQL
python3 scripts/import_tags.py <点位文件.txt> \
  --server-id <server_id> \
  --server-name "<server_name>" \
  --master-url "opc.tcp://<opc_server_ip>:<port>" \
  --desc "<server_desc>" > import_tags.sql

# 若目标库中对应 server 已存在，请移除 SQL 中的 INSERT INTO server 块以防主键冲突
```

### 步骤 2：从 iFIX CSV 回填中文描述 (`update_desc_from_csv.py`)
iFIX 导出的 CSV 通常为 **GBK 编码**，列名包含 `Tag Name` 和 `Description`：
```bash
python3 scripts/update_desc_from_csv.py <ifix_tags.csv> \
  --server-id <server_id> \
  --encoding gbk > update_desc.sql
```

### 步骤 3：报警清单 Excel 导入与订正 (`import_alarm_xlsx.py`)
```bash
# 模式 1：生成完整 INSERT SQL (利用 --opc-tags 自动补齐前缀，指定 --order-start 续接序号)
python3 scripts/import_alarm_xlsx.py <清单.xlsx> \
  --opc-tags <ns2_tags.txt> \
  --order-start <start_order> \
  -o import_alarm.sql

# 模式 2：仅更新已有 tag 的 address 映射全路径
python3 scripts/import_alarm_xlsx.py <清单.xlsx> \
  --opc-tags <ns2_tags.txt> \
  --mode update-address \
  -o update_address.sql
```

### 步骤 4：预检、备份与管道导入
```bash
# 1. 导入前备份 tag 表
ssh <target_host> "docker exec data-hub.db pg_dump -U postgres -d <dbname> -t tag --data-only" > tag_backup_$(date +%Y%m%d).sql

# 2. 管道执行导入
ssh <target_host> "docker exec -i data-hub.db psql -U postgres -d <dbname> -v ON_ERROR_STOP=1" < import_tags.sql

# 3. 校验入库结果
ssh <target_host> "docker exec data-hub.db psql -U postgres -d <dbname> -c 'SELECT server, COUNT(*) FROM tag GROUP BY server;'"
```

---

## 5. 核心避坑与运维原则

1. **严禁重启 `data-hub.app` 容器**：
   - Data-Hub 内置增量订阅与热重载机制。
   - SQL 批量导入后，只需在 Web UI 点击对应 Server 的 **“重启订阅”**，或调用接口：
     ```bash
     curl -X POST "http://<data_hub_ip>:9090/monitor/restart?server=<server_id>"
     ```
   - **订阅验证标准**：重启后应用日志（挂载于 `./logs/opc/log-<日期>.log`）出现 `Batch subscription completed: N/N addresses succeeded`（N 为本批增删地址数）即订阅成功。
   - 严禁重启应用容器，避免引起不必要的 OPC 连接断开与采集抖动。
2. **PostgreSQL 关键字**：`"desc"`、`"group"`、`"order"` 必须加双引号。
3. **主键与唯一性**：导入前必须确认 `tag.id` 不与现有库中其他点位冲突；增量导入必须指定 `--order-start`。
4. **导出产物完整性校验**：经 `ssh` 管道导出的备份/SQL 文件可能混入终端控制序列等噪声行（如 `\x1b[=0u`），使用前必须校验：确认 COPY 结束标记 `\.` 存在、数据行数与预期一致，并清理尾部噪声行（否则 psql 恢复/执行时会报语法错误）。
5. **库名差异适配**：`import_alarm_xlsx.py` 默认以 `-d datahub` 查询 server 表（haitang 现场库名即 `datahub`）；其他现场先用 `psql -l` 确认真实库名，再用 `--db-cmd` 覆盖查询命令，导入管道命令中的库名按现场实际填写（标准库名通常为 `data-hub`）。
