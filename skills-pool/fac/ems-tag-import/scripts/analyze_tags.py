#!/usr/bin/env python3
"""Analyze EMS tag source files and generate deterministic import SQL."""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ALIASES = {
    "id": {"tag", "id", "tagname", "tag_name", "name", "标签", "标签名", "点位", "点位名称"},
    "desc": {"desc", "description", "tag_desc", "描述", "描述信息", "说明", "标签描述"},
    "energy": {"energy_type", "energytype", "energy", "能源类型", "能源"},
    "location": {"location", "area", "region", "区域键", "区域", "位置", "车间", "产线"},
    "order": {"order", "sequence", "序号", "顺序"},
    "tag_type": {"tag_type", "tagtype", "标签类型"},
    "value_type": {"value_type", "valuetype", "值类型"},
    "source": {"source", "source_id", "数据源", "采集源"},
    "virtual_formula": {"virtual_tag_formula", "formula", "虚拟标签公式"},
    "option": {"option", "options", "配置", "选项"},
}


def norm(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).replace("\ufeff", "").strip().casefold()
    return re.sub(r"[\W_]+", "", text, flags=re.UNICODE)


ALIAS_LOOKUP = {norm(alias): key for key, aliases in ALIASES.items() for alias in aliases}


def text(value: Any) -> str:
    return "" if value is None else str(value).replace("\ufeff", "").strip()


def sql_literal(value: Any) -> str:
    if value is None or value == "":
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def read_csv(path: Path) -> list[dict[str, Any]]:
    raw = path.read_bytes()
    decoded = None
    for encoding in ("utf-8-sig", "gb18030", "gbk"):
        try:
            decoded = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if decoded is None:
        raise ValueError("CSV 无法按 UTF-8/GB18030/GBK 解码")
    sample = decoded[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
    except csv.Error:
        dialect = csv.excel_tab if "\t" in (sample.splitlines()[0] if sample.splitlines() else "") else csv.excel
    rows = list(csv.reader(io.StringIO(decoded), dialect))
    return rows_to_records(rows)


def read_xlsx(path: Path) -> list[dict[str, Any]]:
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise RuntimeError("读取 .xlsx 需要 openpyxl，请先安装后重试") from exc
    workbook = load_workbook(path, read_only=True, data_only=True)
    for sheet in workbook.worksheets:
        rows = [list(row) for row in sheet.iter_rows(values_only=True)]
        if any(any(text(cell) for cell in row) for row in rows):
            return rows_to_records(rows)
    return []


def rows_to_records(rows: list[list[Any]]) -> list[dict[str, Any]]:
    rows = [[text(cell) for cell in row] for row in rows]
    while rows and not any(rows[0]):
        rows.pop(0)
    if not rows:
        return []
    header_index = next((i for i, row in enumerate(rows) if any(norm(cell) in ALIAS_LOOKUP for cell in row)), None)
    if header_index is None:
        return [{"id": (row[-1] if row else "")} for row in rows if any(row)]
    headers = rows[header_index]
    records: list[dict[str, Any]] = []
    for row in rows[header_index + 1 :]:
        if not any(text(cell) for cell in row):
            continue
        record = {headers[i] if i < len(headers) else f"column_{i + 1}": row[i] if i < len(row) else "" for i in range(len(headers))}
        records.append(record)
    return records


def read_json(path: Path) -> list[dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(value, dict):
        value = value.get("rows", value.get("tags", value))
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError("JSON 必须是对象数组，或包含 rows/tags 数组")
    return value


def read_txt(path: Path) -> list[dict[str, Any]]:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "gb18030", "gbk"):
        try:
            content = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            content = None
    if content is None:
        raise ValueError("TXT 无法按 UTF-8/GB18030/GBK 解码")
    return [{"id": line.split("\t")[-1].strip()} for line in content.splitlines() if line.strip()]


def read_source(path: Path, fmt: str) -> list[dict[str, Any]]:
    actual = fmt if fmt != "auto" else path.suffix.lower().lstrip(".")
    if actual in {"csv", "tsv"}:
        return read_csv(path)
    if actual in {"xlsx", "xlsm"}:
        return read_xlsx(path)
    if actual == "json":
        return read_json(path)
    if actual in {"txt", "text", ""}:
        return read_txt(path)
    raise ValueError(f"不支持的输入格式: {actual}")


def read_energy_types(path: Path | None) -> list[dict[str, Any]]:
    if path is None:
        return []
    if path.suffix.lower() == ".json":
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(value, dict):
            value = value.get("energy_types", value.get("rows", value))
        if isinstance(value, dict):
            value = [value]
        if not isinstance(value, list):
            raise ValueError("能源字典 JSON 必须是对象数组")
        return [row if isinstance(row, dict) else {"id": row} for row in value]
    raw = path.read_bytes()
    decoded = None
    for encoding in ("utf-8-sig", "gb18030", "gbk"):
        try:
            decoded = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if decoded is None:
        raise ValueError("能源字典无法解码")
    lines = [line for line in decoded.splitlines() if line.strip()]
    if not lines:
        return []
    delimiter = "\t" if "\t" in lines[0] else ","
    first = lines[0].split(delimiter)
    has_header = any(norm(x) in {"id", "name", "catalog", "symbol", "能源类型"} for x in first)
    if has_header:
        return list(csv.DictReader(lines, delimiter=delimiter))
    return [{"id": p[0] if len(p) > 0 else "", "name": p[1] if len(p) > 1 else "", "catalog": p[2] if len(p) > 2 else "", "symbol": p[3] if len(p) > 3 else "", "parent": p[4] if len(p) > 4 else "", "hidden": p[5] if len(p) > 5 else ""} for p in (line.split("\t") for line in lines)]


def canonical_record(record: dict[str, Any]) -> tuple[dict[str, str], list[str]]:
    canonical: dict[str, str] = {}
    unknown: list[str] = []
    for key, value in record.items():
        field = ALIAS_LOOKUP.get(norm(key))
        if field:
            canonical[field] = text(value)
        elif text(key):
            unknown.append(text(key))
    return canonical, unknown


def energy_lookup(rows: list[dict[str, Any]]) -> tuple[dict[str, int], dict[str, set[int]]]:
    lookup: dict[str, set[int]] = defaultdict(set)
    for row in rows:
        normalized_row = {norm(key): value for key, value in row.items()}
        try:
            eid = int(text(normalized_row.get("id")))
        except (TypeError, ValueError):
            continue
        for key in ("id", "name", "catalog", "symbol"):
            value = norm(normalized_row.get(key))
            if value:
                lookup[value].add(eid)
    return ({key: next(iter(ids)) for key, ids in lookup.items() if len(ids) == 1},
            {key: ids for key, ids in lookup.items() if len(ids) > 1})


def parse_mapping(path: Path | None) -> dict[str, int]:
    if path is None:
        return {}
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError("--energy-map-file 必须是 {来源值: energy_type_id} JSON 对象")
    result = {}
    for key, item in value.items():
        result[norm(key)] = int(item)
    return result


def build_tag_sql(tags: list[dict[str, Any]]) -> str:
    columns = '(id, "desc", energy_type, "order", tag_type, value_type, source, virtual_tag_formula, "option")'
    values = []
    for tag in tags:
        values.append("(" + ", ".join(sql_literal(tag.get(k)) for k in ("id", "desc", "energy_type", "order", "tag_type", "value_type", "source", "virtual_formula", "option")) + ")")
    return """-- Generated by ems-tag-import; review before execution.\nBEGIN;\nINSERT INTO tag %s\nVALUES\n%s\nON CONFLICT (id) DO UPDATE SET\n  \"desc\" = EXCLUDED.\"desc\",\n  energy_type = EXCLUDED.energy_type,\n  \"order\" = EXCLUDED.\"order\",\n  tag_type = EXCLUDED.tag_type,\n  value_type = EXCLUDED.value_type,\n  source = EXCLUDED.source,\n  virtual_tag_formula = EXCLUDED.virtual_tag_formula,\n  \"option\" = EXCLUDED.\"option\";\nCOMMIT;\n""" % (columns, ",\n".join(values))


def build_location_sql(pairs: list[tuple[str, str]], expand: bool) -> str:
    if not pairs:
        return "-- No location associations found.\n"
    values = ",\n".join(f"({sql_literal(location)}, {sql_literal(tag)})" for location, tag in pairs)
    if not expand:
        body = f"INSERT INTO location_tags (location, tag) VALUES\n{values}\nON CONFLICT (location, tag) DO NOTHING;"
    else:
        body = f"""WITH RECURSIVE input(location, tag) AS (\n  VALUES\n  {values}\n), expanded(location, tag) AS (\n  SELECT location, tag FROM input\n  UNION\n  SELECT l.parent, e.tag\n  FROM expanded e\n  JOIN location l ON l.id = e.location\n  WHERE l.parent IS NOT NULL AND l.parent <> '-' AND l.parent <> l.id\n)\nINSERT INTO location_tags (location, tag)\nSELECT location, tag FROM expanded\nON CONFLICT (location, tag) DO NOTHING;"""
    return "-- Generated by ems-tag-import; review before execution.\nBEGIN;\n" + body + "\nCOMMIT;\n"


def build_combined_sql(tag_sql: str, location_sql: str) -> str:
    """Put both statements in one transaction to avoid a half-import."""
    sections = []
    for sql in (tag_sql, location_sql):
        body = sql
        body = re.sub(r"\A-- Generated by ems-tag-import; review before execution\.\n", "", body)
        body = re.sub(r"\ABEGIN;\n", "", body)
        body = re.sub(r"\nCOMMIT;\n\Z", "\n", body)
        sections.append(body.strip())
    return "-- Generated by ems-tag-import; review before execution.\nBEGIN;\n" + "\n\n".join(sections) + "\nCOMMIT;\n"


def report_markdown(path: str, total: int, tags: list[dict[str, Any]], errors: list[str], warnings: list[str], unknown: Counter[str], unresolved: Counter[str], pairs: list[tuple[str, str]], energy_file: bool) -> str:
    lines = ["# EMS 标签导入分析报告", "", f"- 输入：`{path}`", f"- 输入行数：{total}", f"- 可生成标签数：{len(tags)}", f"- 区域关联数：{len(pairs)}", f"- 能源字典：{'已提供' if energy_file else '未提供'}", ""]
    lines += ["## 错误", ""] + ([f"- {item}" for item in errors] or ["- 无"])
    lines += ["", "## 警告", ""] + ([f"- {item}" for item in warnings] or ["- 无"])
    lines += ["", "## 未解析能源类型", ""]
    if unresolved:
        lines += [f"- `{key or '<空值>'}`：{count} 行" for key, count in sorted(unresolved.items())]
    else:
        lines.append("- 无")
    lines += ["", "## 未识别列", ""]
    lines += [f"- `{key}`：{count} 次" for key, count in sorted(unknown.items())] or ["- 无"]
    lines += ["", "## 默认值", "", "- 描述为空时使用标签 ID。", "- 未提供顺序时使用输入行号。", "- `tag_type` 默认 1，`value_type` 默认 0。"]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze source tags and generate EMS import SQL")
    parser.add_argument("source", type=Path)
    parser.add_argument("--format", choices=["auto", "csv", "tsv", "xlsx", "xlsm", "json", "txt"], default="auto")
    parser.add_argument("--energy-types-file", type=Path)
    parser.add_argument("--energy-map-file", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("."))
    parser.add_argument("--no-expand-location-parents", action="store_true")
    parser.add_argument("--allow-unverified-numeric-energy-types", action="store_true")
    parser.add_argument("--tag-type-default", type=int, default=1)
    parser.add_argument("--value-type-default", type=int, default=0)
    args = parser.parse_args()
    errors: list[str] = []
    warnings: list[str] = []
    try:
        records = read_source(args.source, args.format)
        energy_rows = read_energy_types(args.energy_types_file)
        explicit_map = parse_mapping(args.energy_map_file)
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    energy_map, ambiguous = energy_lookup(energy_rows)
    known_energy_ids = set(energy_map.values())
    for key, ids in ambiguous.items():
        warnings.append(f"能源字典值 `{key}` 对应多个 ID：{sorted(ids)}，不会自动匹配")
    tags: list[dict[str, Any]] = []
    pairs: list[tuple[str, str]] = []
    unknown_columns: Counter[str] = Counter()
    unresolved: Counter[str] = Counter()
    seen: set[str] = set()
    for row_number, raw in enumerate(records, 1):
        record, unknown = canonical_record(raw)
        unknown_columns.update(unknown)
        tag_id = record.get("id", "")
        if not tag_id:
            errors.append(f"第 {row_number} 行缺少标签 ID")
            continue
        if tag_id in seen:
            errors.append(f"第 {row_number} 行标签 ID 重复：{tag_id}")
            continue
        seen.add(tag_id)
        energy_raw = record.get("energy", "")
        energy_id: int | None = None
        if energy_raw and re.fullmatch(r"[+-]?\d+", energy_raw):
            energy_id = int(energy_raw)
            if energy_rows and energy_id not in known_energy_ids:
                errors.append(f"第 {row_number} 行 energy_type={energy_id} 不存在于提供的 energy_type 字典")
            elif not energy_rows and not args.allow_unverified_numeric_energy_types:
                errors.append(f"第 {row_number} 行 energy_type={energy_id} 未校验；请提供 energy_types.tsv，或显式使用 --allow-unverified-numeric-energy-types")
            elif not energy_rows:
                warnings.append(f"第 {row_number} 行 energy_type={energy_id} 未由数据库校验")
        elif energy_raw:
            energy_id = explicit_map.get(norm(energy_raw), energy_map.get(norm(energy_raw)))
            if energy_id is not None and energy_rows and energy_id not in known_energy_ids:
                errors.append(f"第 {row_number} 行映射到 energy_type={energy_id}，但该 ID 不在提供的字典中")
        if energy_id is None:
            unresolved[energy_raw] += 1
            continue
        desc = record.get("desc", "")
        if not desc:
            desc = tag_id
            warnings.append(f"第 {row_number} 行描述为空，使用标签 ID")
        order = record.get("order", "") or str(row_number)
        try:
            order_int = int(order)
            source_int = int(record["source"]) if record.get("source") else None
            tag_type = int(record.get("tag_type", "") or args.tag_type_default)
            value_type = int(record.get("value_type", "") or args.value_type_default)
        except ValueError:
            errors.append(f"第 {row_number} 行整数列格式错误（order/source/tag_type/value_type）")
            continue
        if tag_type not in {0, 1, 2, 3}:
            errors.append(f"第 {row_number} 行 tag_type={tag_type} 不在 0/1/2/3")
        if value_type not in {0, 1, 2}:
            errors.append(f"第 {row_number} 行 value_type={value_type} 不在 0/1/2")
        tag = {"id": tag_id, "desc": desc, "energy_type": energy_id, "order": order_int, "tag_type": tag_type, "value_type": value_type, "source": source_int, "virtual_formula": record.get("virtual_formula") or None, "option": record.get("option") or None}
        tags.append(tag)
        location = record.get("location", "")
        if location:
            pairs.append((location, tag_id))

    if unresolved:
        errors.append("存在未解析的 energy_type；请查询 energy_type 表或提供 --energy-map-file 后重试")
    if not records:
        errors.append("输入文件没有数据行")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report = report_markdown(str(args.source), len(records), tags, errors, warnings, unknown_columns, unresolved, pairs, bool(args.energy_types_file))
    (args.output_dir / "import_report.md").write_text(report, encoding="utf-8")
    if not errors:
        tag_sql = build_tag_sql(tags)
        location_sql = build_location_sql(sorted(set(pairs)), not args.no_expand_location_parents)
        (args.output_dir / "tag_import.sql").write_text(tag_sql, encoding="utf-8")
        (args.output_dir / "location_tags_import.sql").write_text(location_sql, encoding="utf-8")
        (args.output_dir / "ems_tag_import.sql").write_text(build_combined_sql(tag_sql, location_sql), encoding="utf-8")
        print(f"已生成：{args.output_dir / 'ems_tag_import.sql'}、{args.output_dir / 'tag_import.sql'}、{args.output_dir / 'location_tags_import.sql'}、{args.output_dir / 'import_report.md'}")
        return 0
    print(f"分析未通过，共 {len(errors)} 个错误；已生成报告 {args.output_dir / 'import_report.md'}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
