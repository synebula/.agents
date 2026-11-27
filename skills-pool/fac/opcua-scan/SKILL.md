---
name: opcua-scan
description: "Scan and browse OPC UA server address space in batches without value reads, exporting tags (ns2_tags.txt, opcua_tags.csv/json). Use when asked to: scan OPC UA server, 扫描点位, 探测 OPC UA 地址空间, 发现 tag, 导出点位清单, 提取 ns2 tag. Includes interactive collection of missing target server / jump host info, SSH tunnel setup, and BFS batch scanning."
---

# OPC UA 地址空间批量扫描 (opcua-scan)

通过 BFS 批量 Browse 遍历 OPC UA 服务器的 `Objects` 空间，导出业务点位清单（CSV / JSON / `ns=2` 纯列表）。
核心设计：**只浏览地址空间结构，不读任何属性值**，极大降低请求量并消除超时风险。

---

## ⚠️ 前置门禁：连接要素收集与缺漏主动提示

当用户提出扫描需求时，**Agent 必须首先核验以下连接要素**。若用户未提供或信息不全，**必须主动停下并向用户提问获取**，严禁使用盲猜或过时默认地址：

1. **目标 OPC UA 服务器地址**：内网 IP 与端口（必须是 `<opc_server_ip>:<opc_server_port>`，常见默认端口如 `49310` 或 `4840`）。
2. **网络访问方式与跳板机**：
   - 是否可直连？
   - 若位于隔离内网，需要通过哪台跳板机（使用 `<jump_host>`，现场通常形如 `ems.<name>`）建立 SSH 隧道？
3. **本地转发端口**：建议默认使用 `49320`（避免端口占用且必须低于 65535）。
4. **输出定制**（可选）：是否有特定点位前缀（如 `<prefix>`）或指定产物保存目录。

### 缺漏提问模板示例
> “收到扫描请求。请先提供或确认目标 OPC UA 服务器的连接信息：
> 1. 目标 OPC UA 服务器的内网 IP 与端口是什么？（例如 `<opc_server_ip>:<opc_server_port>`）
> 2. 访问该内网需要使用哪台跳板机？（例如 `<jump_host>` / `ems.<name>`）
> 3. 是否有指定的文件输出目录或点位前缀？”

---

## 标准执行工作流 (SOP)

### 1. 建立 SSH 端口映射隧道（若需要跳板机）

```bash
# 格式：ssh -f -N -L <本地端口>:<opc_server_ip>:<opc_server_port> <jump_host>
ssh -f -N -L 49320:<opc_server_ip>:<opc_server_port> <jump_host>
```

> [!NOTE]
> 检查隧道是否就绪：`pgrep -af 'ssh -f -N -L 49320'`

### 2. 运行扫描脚本

脚本位于当前 Skill 的 `scripts/scan_opcua.py`，依托系统的 `uv` 动态运行，无需任何本地 `.venv`：

```bash
# 进入发布或联调目录
cd /home/alex/data/projects/1.doc/4.publish

# 执行扫描（以映射到本地 49320 为例，输出到指定目录）
uv run --with asyncua .agents/skills/opcua-scan/scripts/scan_opcua.py \
  --url "opc.tcp://127.0.0.1:49320" \
  -o ./output \
  -p "gds_"
```

#### 参数说明
| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-u`, `--url` | 目标 OPC UA 连接串（亦可读 `OPCUA_URL` 环境变量） | 必填（无默认） |
| `-o`, `--output-dir` | 产物输出目录 | `.` (当前目录) |
| `-p`, `--prefix` | 文件名前缀（如 `gds_` 产出 `gds_ns2_tags.txt`） | `""` |
| `-b`, `--batch` | 单次 Browse 批量节点数 | `50` |
| `-t`, `--timeout` | 连接与网络超时（秒） | `15.0` |
| `--show-tunnel` | 打印 SSH 隧道建立命令模板及示例 | - |

### 3. 产物核验与下游流转

扫描完成后在输出目录下生成 3 份文件：

| 文件 | 内容与用途 |
|------|------------|
| `<prefix>ns2_tags.txt` | `ns=2;s=*` 业务 tag 纯列表（每行一个），供下游导入脚本消费 |
| `<prefix>opcua_tags.csv` | 完整节点清单：包含 `path`、`tag`、`browse_name`、`display_name`、`node_class` |
| `<prefix>opcua_tags.json` | 同上内容的 JSON 结构化数据 |

**下游流转指引**：
- 若需将扫描出的点位导入 Data-Hub 数据库，流转至当前 Skill 目录下的 `.agents/skills/opc-tag-import`。
- 若需结合特定现场业务报表/机台清单导入，流转至对应项目目录（例如 `3.project/<project_name>/`）。

### 4. 释放 SSH 隧道

扫描确认完成后，及时关闭临时后台端口映射：

```bash
pkill -f 'ssh -f -N -L 49320'
```

---

## 核心避坑要点 (asyncua 2.x API)

1. **绝对不要逐节点 `read_value()`**：工控网关（如 iFIX 网关）响应较慢，逐点读取数百/数千点会引发严重超时甚至阻塞服务端；纯结构 Browse 批量仅需数秒。
2. **`DataValue.Value` 是大写 `V`**：`asyncua 2.x` 中属性值位于 `DataValue.Value`(Variant)，解包需访问 `.Value`，旧教程的 `dv.value` 会静默返回空。
3. **API 变动**：`get_children_and_refs` 在 2.x 已彻底废弃，采用底层的 `uaclient.browse()` 配合 `BrowseParameters` 进行批量浏览。
4. **端口范围**：SSH 本地转发端口上限为 65535，切勿配置如 `149310` 这类超限端口，会导致 `Bad local forwarding specification` 报错。
