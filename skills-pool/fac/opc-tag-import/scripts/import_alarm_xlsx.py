#!/usr/bin/env python3
"""iFMCS 报警点位清单 xlsx -> datahub.tag INSERT / UPDATE 脚本。

映射口径(2026-09 既定):
  id=事件通知代码, address=完整 NodeId(ns=2;s=<通道>.<PLC>.<机台点位>), "group"=警报代码, "desc"=警报说明,
  server=按 xlsx 子系统代码匹配 server 表(CDS/GDS), status=1, "order"=1..N 自增,
  warning_level=NULL, 其余列不写。

核心增强:
  1. 模板过滤: 自动跳过 iFMCS 模板的示例行与填表指引说明行。
  2. 前缀补全与地址校正 (--opc-tags <ns2_tags.txt>):
     通过扫描出的真实 OPC UA 节点空间, 自动补全“机台”缺少的前缀, 纠正命名差异(_ALM -> _ALARM, HT_H2_2F -> HT_F2_2F),
     确保生成的 address 100% 可在 OPC UA 服务器上订阅。
  3. 模式支持 (--mode insert | update-address):
     - insert: 生成全量/增量 INSERT SQL
     - update-address: 生成 UPDATE tag SET address = ... WHERE id = ...
  4. 回填 Excel (--update-xlsx): 将补全后的全路径机台写回 xlsx 的“机台”列。

用法:
  # 1. 增量导入并自动补全 NodeId 前缀
  python3 import_alarm_xlsx.py <清单.xlsx> --opc-tags opcua-scan/ns2_tags.txt --order-start 113 -o /tmp/import.sql

  # 2. 直接生成 address 修复 UPDATE SQL
  python3 import_alarm_xlsx.py <清单.xlsx> --opc-tags opcua-scan/ns2_tags.txt --mode update-address -o /tmp/update.sql

  # 3. 回填更新 Excel 中的“机台”列为全路径
  python3 import_alarm_xlsx.py <清单.xlsx> --opc-tags opcua-scan/ns2_tags.txt --update-xlsx
"""
import argparse
import subprocess
import sys

import openpyxl

REQUIRED = ["警报代码", "机台", "事件通知代码", "警报说明"]
REMOTE_PSQL = ("docker exec data-hub.db psql -U postgres -d datahub -At "
               "-c 'SELECT id, name, status FROM server ORDER BY id'")


def esc(v):
    return str(v).strip().replace("'", "''")


def is_template_row(r):
    text = " ".join(str(c) for c in r if c)
    if any(k in text for k in ("既有项目示例", "清除后重新填写", "申请接入AMS系统")):
        return True
    if "GMS_201A_20_DT_BCL3_VMB20_EXH" in text:
        return True
    return False


def load_opc_tags(path):
    with open(path, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f if line.strip().startswith("ns=2;s="))


def resolve_nodeid(notice_code, machine, opc_tags):
    if not opc_tags:
        return f"ns=2;s={machine}"

    candidates = [notice_code, machine]
    if notice_code.endswith("_ALM"):
        candidates.append(notice_code[:-4] + "_ALARM")
    if machine.endswith("_ALM"):
        candidates.append(machine[:-4] + "_ALARM")
    if notice_code.startswith("HT_H2_2F_"):
        candidates.append("HT_F2_2F_" + notice_code[len("HT_H2_2F_"):])
    if machine.startswith("HT_H2_2F_"):
        candidates.append("HT_F2_2F_" + machine[len("HT_H2_2F_"):])

    exact = f"ns=2;s={machine}"
    if exact in opc_tags:
        return exact

    for cand in candidates:
        hits = [t for t in opc_tags if t.endswith("." + cand)]
        if len(hits) == 1:
            return hits[0]

    for cand in candidates:
        hits = [t for t in opc_tags if cand in t]
        if len(hits) == 1:
            return hits[0]

    return None


def load_rows(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = list(ws.iter_rows(values_only=True))
    header_idx = next(
        (i for i, r in enumerate(rows)
         if r and all(col in [str(c).strip() for c in r if c] for col in REQUIRED)),
        None,
    )
    if header_idx is None:
        sys.exit(f"未找到含 {REQUIRED} 表头的行")
    header = [str(c).strip() if c else "" for c in rows[header_idx]]
    names = REQUIRED + (["子系统代码"] if "子系统代码" in header else [])
    col = {name: header.index(name) for name in names}
    out = []
    for row_num, r in enumerate(rows[header_idx + 1:], start=header_idx + 2):
        if r is None or not any(r):
            continue
        if is_template_row(r):
            continue
        out.append((row_num, tuple(r[col[name]] for name in names)))
    return out, "子系统代码" in col, header_idx, col


def update_excel_machine_column(path, updates, machine_col_idx):
    wb = openpyxl.load_workbook(path)
    ws = wb[wb.sheetnames[0]]
    for row_num, new_machine in updates:
        ws.cell(row=row_num, column=machine_col_idx + 1).value = new_machine
    wb.save(path)
    print(f"已回填更新 {len(updates)} 行到 {path} 的【机台】列")


def load_servers(db_cmd):
    if db_cmd is None:
        p = subprocess.run(["ssh", "ems.ht", REMOTE_PSQL], capture_output=True, text=True)
    else:
        p = subprocess.run(db_cmd, shell=True, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"查询 server 表失败: {p.stderr.strip()}")
    servers = []
    for line in p.stdout.splitlines():
        parts = [x.strip() for x in line.split("|")]
        if len(parts) == 3 and parts[0].isdigit():
            servers.append({"id": int(parts[0]), "name": parts[1]})
    return servers


def resolve_server(code, servers):
    c = code.strip().upper()
    hits = [s for s in servers if s["name"].upper() == c] or \
           [s for s in servers if c in s["name"].upper()]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        avail = ", ".join(f"{s['id']}={s['name']}" for s in servers)
        sys.exit(f"子系统代码 [{code}] 在 server 表无匹配, 可用: {avail}(新服务器先注册 server 记录)")
    sys.exit(f"子系统代码 [{code}] 匹配到多个 server: {hits}, 请人工确认")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx")
    ap.add_argument("--opc-tags", default=None,
                    help="OPC UA 扫描得到的 ns2_tags.txt 路径，用于精确补全 NodeId 前缀")
    ap.add_argument("--mode", choices=["insert", "update-address"], default="insert",
                    help="运行模式: insert (生成 INSERT SQL, 默认) 或 update-address (生成 UPDATE address SQL)")
    ap.add_argument("--update-xlsx", action="store_true",
                    help="是否将解析出的全路径回填到原始 Excel 文件的【机台】列")
    ap.add_argument("--server-id", type=int, default=None,
                    help="回退 server id(仅当 xlsx 无'子系统代码'列时使用)")
    ap.add_argument("--order-start", type=int, default=1,
                    help="order 起始值(默认 1; 增量导入时可指定，如接续已有最大 order + 1)")
    ap.add_argument("--truncate", action="store_true", help="导入前 TRUNCATE tag(先备份!)")
    ap.add_argument("--db-cmd", default=None,
                    help="覆盖 server 表查询命令(默认 ssh ems.ht 上 psql, 参数列表直调)")
    ap.add_argument("-o", "--output", default=None)
    args = ap.parse_args()

    opc_tags = load_opc_tags(args.opc_tags) if args.opc_tags else set()

    data_with_rows, has_subsys, header_idx, col_map = load_rows(args.xlsx)
    if not has_subsys and args.server_id is None:
        sys.exit("xlsx 无'子系统代码'列, 需用 --server-id 指定 server")

    servers = load_servers(args.db_cmd)
    code_cache = {}

    values, update_sqls, ids = [], [], []
    excel_updates = []

    for idx, (row_num, row) in enumerate(data_with_rows, 1):
        order_val = args.order_start + idx - 1
        alarm_code, machine, notice_code, desc = (str(x).strip() for x in row[:4])
        subsys = str(row[4]).strip() if has_subsys else None
        for name, v in zip(REQUIRED, (alarm_code, machine, notice_code, desc)):
            if not v:
                sys.exit(f"第 {row_num} 行 [{name}] 为空")

        full_address = resolve_nodeid(notice_code, machine, opc_tags)
        if full_address is None:
            sys.exit(f"第 {row_num} 行 [{notice_code}] 在 OPC UA 节点空间中无法匹配到有效 NodeId")

        resolved_machine = full_address.replace("ns=2;s=", "")
        excel_updates.append((row_num, resolved_machine))

        if len(notice_code) > 255 or len(desc) > 255 or len(full_address) > 255:
            sys.exit(f"第 {row_num} 行 id/desc/address 超过 varchar(255)")

        if has_subsys:
            if subsys not in code_cache:
                code_cache[subsys] = resolve_server(subsys, servers)
            server_id = code_cache[subsys]["id"]
        else:
            server_id = args.server_id

        attrs_json = f'{{"子系统代码": "{esc(subsys)}"}}' if has_subsys else '{}'
        ids.append(notice_code)
        values.append(
            f"('{esc(notice_code)}', '{esc(full_address)}', "
            f"'{esc(desc)}', '{esc(alarm_code)}', {server_id}, 1, {order_val}, '{esc(attrs_json)}'::jsonb)"
        )
        update_sqls.append(
            f"UPDATE tag SET address = '{esc(full_address)}' WHERE id = '{esc(notice_code)}';"
        )

    if len(ids) != len(set(ids)):
        dup = [x for x in ids if ids.count(x) > 1][0]
        sys.exit(f"事件通知代码重复: {dup}")

    if args.update_xlsx:
        update_excel_machine_column(args.xlsx, excel_updates, col_map["机台"])

    output_path = args.output or ("/tmp/update_address.sql" if args.mode == "update-address" else "/tmp/import_alarm_xlsx.sql")

    if args.mode == "update-address":
        sql = (
            f"-- {args.xlsx} -> UPDATE tag.address\n"
            f"-- 匹配 OPC UA 节点数: {len(update_sqls)}\n"
            "BEGIN;\n\n" + "\n".join(update_sqls) + "\n\nCOMMIT;\n"
        )
    else:
        if has_subsys:
            server_note = ", ".join(k + "->" + str(v["id"]) for k, v in sorted(code_cache.items()))
        else:
            server_note = str(args.server_id)
        truncate = "TRUNCATE tag;\n\n" if args.truncate else ""
        sql = (
            f"-- {args.xlsx} -> datahub.tag\n"
            "-- id=事件通知代码, address=OPC UA 完整 NodeId, \"group\"=警报代码, \"desc\"=警报说明\n"
            "-- server=按子系统代码匹配: " + server_note + "\n"
            "-- status=1, \"order\"=1..N 自增, warning_level=NULL, 其余列默认\n"
            "BEGIN;\n\n" + truncate +
            "INSERT INTO tag (id, address, \"desc\", \"group\", server, status, \"order\", attributes) VALUES\n"
            + ",\n".join(values) + ";\n\nCOMMIT;\n"
        )

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(sql)
    print(f"[{args.mode}] {len(values)} 条记录已生成 -> {output_path}")


if __name__ == "__main__":
    main()
