---
name: ems-tag-import
description: Analyze OPC UA, iFIX, CSV, JSON, or Excel tag lists and generate validated SQL for the EMS `tag` and `location_tags` tables. Use when importing or reviewing EMS energy tags; do not use for the data-hub `tag` table.
metadata:
  short-description: Analyze and generate EMS tag import SQL
---

# EMS 标签分析与导入

本 Skill 只面向 EMS 数据库的能源标签。它与 data-hub/OPC 订阅库的 `tag` 表不同，不能混用。

## EMS 数据模型

当前 EMS `Tag` 领域模型包含以下字段：

| 输入/输出字段 | EMS 列 | 规则 |
|---|---|---|
| 标签 ID | `id` | 必填、主键、去除首尾空白；不能静默合并重复 ID |
| 描述 | `"desc"` | 缺省使用 ID，并在报告中提示 |
| 能源类型 | `energy_type` | 必须是 `energy_type.id`；名称不能直接写入整数列 |
| 顺序 | `"order"` | 缺省按输入行号从 1 开始 |
| 标签类型 | `tag_type` | 缺省 `1`（物理量） |
| 值类型 | `value_type` | 缺省 `0`，只有来源明确时才填 1/2 |
| 采集源 | `source` | 可空，只接受整数 |
| 虚拟公式 | `virtual_tag_formula` | 可空；不为物理量猜测公式 |
| 额外配置 | `"option"` | 可空，原样保存为文本 |

标签与区域通过 `location_tags(location, tag)` 关联。EMS 服务导入时会沿区域父级建立关联；脚本默认生成同等效果的递归 SQL。已有区域必须在 `location` 表中存在，脚本不会创建或修改区域。

## 能源类型决策顺序

不得在 Skill 中硬编码能源类型 ID，也不得仅凭中文关键词静默推断。

1. 如果有现场服务器信息，先使用只读查询导出真实字典：

   ```bash
   ssh ems.<name> "docker exec ems.db psql -U postgres -d ems -At -F $'\\t' -c 'select id,name,catalog,symbol,parent,hidden from energy_type order by id'" > energy_types.tsv
   ```

   用户提供了不同容器名、库名或连接方式时，以用户信息为准。不要把密码写入 Skill、命令历史或产物。

2. 将 `energy_types.tsv` 传给脚本的 `--energy-types-file`。脚本会按 `id`、`name`、`catalog`、`symbol` 精确规范化匹配；同名多 ID 会报错。

3. 如果无法查询服务器，向用户索要 `energy_type` 的 `id/name/catalog/symbol` 清单，或逐项确认报告列出的未映射值。用 JSON 映射文件传入 `--energy-map-file`。

4. 仍未解决的能源类型必须使脚本失败。只有来源本身已给出整数 ID 时，才允许在没有字典的情况下继续；此时必须显式使用 `--allow-unverified-numeric-energy-types`，并在报告中标记“未由数据库校验”。

## 执行流程

1. 检查输入文件和编码，运行分析脚本；脚本支持 UTF-8/GBK/GB18030 CSV、`.xlsx`（需要 `openpyxl`）、JSON，以及每行一个标签 ID 的 TXT。
2. 检查报告中的空 ID、重复 ID、未知能源类型、区域值、未识别列和默认值。
3. 若有未知能源类型，暂停导入并向用户提问；取得映射后重新生成。
4. 审阅 `ems_tag_import.sql`（单事务执行文件）以及拆分预览文件 `tag_import.sql`、`location_tags_import.sql`，确认目标数据库和覆盖范围。
5. 经用户明确要求后，使用目标 EMS 容器中的 `psql -v ON_ERROR_STOP=1` 执行；Skill 本身只生成 SQL，不自动连接或写入数据库。
6. 导入后检查：

   ```sql
   select count(*) from tag;
   select count(*) from location_tags;
   select t.id, t.energy_type
   from tag t left join energy_type e on e.id = t.energy_type
   where e.id is null;
   ```

## 运行命令

```bash
python3 scripts/analyze_tags.py tags.xlsx \
  --energy-types-file energy_types.tsv \
  --output-dir ./ems-tag-import-output
```

常用参数：

- `--energy-map-file mapping.json`：将来源中的能源类型文本映射为 EMS ID，格式为 `{ "来源值": 1 }`。
- `--no-expand-location-parents`：只写入来源给出的区域，不沿 `location.parent` 展开。
- `--allow-unverified-numeric-energy-types`：来源已给出整数 ID，但没有字典时允许继续；报告会保留警告。
- `--tag-type-default`、`--value-type-default`：仅在现场约定不同于模型默认值时使用。

详细输入列别名、输出 SQL 和报告字段见 [references/schema.md](references/schema.md)。脚本是确定性分析工具，不执行 SQL、不删除数据、不覆盖源文件。
