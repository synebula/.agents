# EMS tag 导入参考

## 输入列别名

脚本会忽略大小写、空格、下划线、连字符和 BOM，并将常见列名归一化：

- ID：`tag`, `id`, `tag_name`, `tagname`, `name`, `标签`, `标签名`, `点位`
- 描述：`desc`, `description`, `tag_desc`, `描述`, `描述信息`, `说明`
- 能源：`energy_type`, `energytype`, `energy`, `能源类型`, `能源`
- 区域：`location`, `area`, `region`, `区域键`, `区域`, `位置`, `车间`, `产线`
- 顺序：`order`, `sequence`, `序号`, `顺序`
- 标签类型：`tag_type`, `tagtype`, `标签类型`
- 值类型：`value_type`, `valuetype`, `值类型`
- 采集源：`source`, `source_id`, `数据源`, `采集源`
- 虚拟公式：`virtual_tag_formula`, `formula`, `虚拟标签公式`
- 选项：`option`, `options`, `配置`, `选项`

TXT 没有表头时，每行（或 tab 分隔行的最后一列）作为 `id`，其他字段必须通过映射文件或后续 SQL 补充。

## energy_types.tsv

推荐由以下查询导出，字段顺序不可变：

```sql
select id,name,catalog,symbol,parent,hidden
from energy_type
order by id;
```

脚本也接受带表头 CSV/TSV，至少包含 `id` 和 `name` 之一。名称匹配会检查 `name`、`catalog`、`symbol`，并拒绝一个来源值对应多个 ID 的情况。

## 产物

- `ems_tag_import.sql`：推荐执行的单事务文件，包含标签和区域关联，避免两份 SQL 分开执行造成半导入。
- `tag_import.sql`：事务包裹的 `tag` upsert。列名按 EMS 当前模型输出，关键字列使用双引号。
- `location_tags_import.sql`：区域关联 upsert；默认用 `WITH RECURSIVE` 沿 `location.parent` 向上展开，终止于 `NULL`、`-` 或自环。
- `import_report.md`：行数、重复、空值、能源映射、区域和未识别列统计。报告中的错误意味着脚本退出码非 0。

脚本不会生成 `tag_record`、`kpi_tag`、`location` 或 `location_energy_types` 数据。若区域还不存在，应先走 EMS 区域建模流程；`location_energy_types` 需由区域能源类型配置单独维护。
