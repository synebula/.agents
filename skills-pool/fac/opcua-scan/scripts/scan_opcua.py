#!/usr/bin/env python3
"""
Browse an OPC UA address space in batches and export all node ids (tags) without reading values.
Supports direct connections and SSH tunnel forwarded endpoints.
"""
import argparse
import asyncio
import csv
import json
import os
import sys
from pathlib import Path

NODE_CLASS_NAMES = {
    1: "Object",
    2: "Variable",
    3: "Method",
    4: "ObjectType",
    5: "VariableType",
    6: "ReferenceType",
    7: "DataType",
    8: "View",
}

TUNNEL_TEMPLATE = """
================================================================================
【SSH 隧道建立指南】现场隔离内网 OPC UA 服务器访问
================================================================================
当 OPC UA 服务器位于隔离工控内网时，需通过可连通内网的跳板机（如现场主机 ems.<name>）建立端口转发：

1. 建立后台 SSH 端口映射隧道：
   ssh -f -N -L <本地端口>:<opc_server_ip>:<opc_server_port> <jump_host>

   示例（通过跳板机映射现场网关到本地 49320）：
   ssh -f -N -L 49320:<opc_server_ip>:49310 <jump_host>

2. 运行扫描脚本：
   uv run --with asyncua scan_opcua.py --url opc.tcp://127.0.0.1:49320 -o ./output

3. 扫描完毕后清理/关闭隧道：
   pkill -f 'ssh -f -N -L 49320'
================================================================================
"""


def print_missing_url_help():
    print(
        """
[错误] 缺少目标 OPC UA 服务器连接地址！

请通过 --url / -u 参数或设置环境变量 OPCUA_URL。

常见使用方式：
1. 直连目标服务器：
   uv run --with asyncua scan_opcua.py --url opc.tcp://<opc_server_ip>:<opc_server_port> -o ./output

2. 通过 SSH 跳板机隧道访问（推荐）：
   - 先执行端口转发:
     ssh -f -N -L 49320:<opc_server_ip>:<opc_server_port> <jump_host>
   - 再指定本地转发端口扫描:
     uv run --with asyncua scan_opcua.py --url opc.tcp://127.0.0.1:49320 -o ./output

查看完整隧道帮助请运行:
   python3 scan_opcua.py --show-tunnel
""",
        file=sys.stderr,
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="批量扫描 OPC UA 地址空间并导出点位 tag（无值读取，极速遍历）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=TUNNEL_TEMPLATE,
    )
    parser.add_argument(
        "-u",
        "--url",
        default=os.environ.get("OPCUA_URL"),
        help="OPC UA 服务器 URL（如 opc.tcp://127.0.0.1:49320），亦可由环境变量 OPCUA_URL 指定",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        default=".",
        help="产物导出目录（默认当前目录）",
    )
    parser.add_argument(
        "-p",
        "--prefix",
        default="",
        help="导出文件名前缀（例如 'gds_' 将生成 'gds_ns2_tags.txt' 等）",
    )
    parser.add_argument(
        "-b",
        "--batch",
        type=int,
        default=50,
        help="单次 Browse 请求批量节点数（默认 50）",
    )
    parser.add_argument(
        "-t",
        "--timeout",
        type=float,
        default=15.0,
        help="网络与连接超时时间（秒，默认 15）",
    )
    parser.add_argument(
        "--session-timeout",
        type=int,
        default=120000,
        help="Session 超时时间（毫秒，默认 120000）",
    )
    parser.add_argument(
        "--show-tunnel",
        action="store_true",
        help="查看 SSH 隧道建立命令模板与说明",
    )
    return parser.parse_args()


def make_desc(ua, nodeid):
    d = ua.BrowseDescription()
    d.NodeId = nodeid
    d.BrowseDirection = ua.BrowseDirection.Forward
    d.ReferenceTypeId = ua.NodeId(ua.ObjectIds.HierarchicalReferences)
    d.IncludeSubtypes = True
    d.NodeClassMask = 0
    d.ResultMask = ua.BrowseResultMask.All
    return d


async def bfs(client, ua, batch_size):
    rows = []
    visited = set()
    queue = [(client.nodes.objects.nodeid, ["Objects"])]
    while queue:
        batch = queue[:batch_size]
        del queue[:batch_size]
        params = ua.BrowseParameters()
        params.NodesToBrowse = [make_desc(ua, nid) for nid, _ in batch]
        results = await client.uaclient.browse(params)
        for (nid, path), res in zip(batch, results):
            if res.StatusCode is not None and res.StatusCode.is_bad():
                continue
            for ref in res.References or []:
                tag = ref.NodeId.to_string()
                if tag in visited:
                    continue
                visited.add(tag)
                name = ref.BrowseName.Name if ref.BrowseName else ""
                disp = ref.DisplayName.Text if ref.DisplayName else ""
                nclass = int(ref.NodeClass or 0)
                new_path = path + [name]
                rows.append(
                    {
                        "path": "/" + "/".join(new_path),
                        "tag": tag,
                        "browse_name": name,
                        "display_name": disp,
                        "node_class": NODE_CLASS_NAMES.get(nclass, str(nclass)),
                    }
                )
                queue.append((ref.NodeId, new_path))
    return rows


async def run_scan(args):
    try:
        from asyncua import Client
        from asyncua import ua
    except ImportError:
        print(
            "[错误] 未找到 asyncua 模块。请使用: uv run --with asyncua scripts/scan_opcua.py ...",
            file=sys.stderr,
        )
        sys.exit(1)

    url = args.url
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    prefix = args.prefix
    out_csv = out_dir / f"{prefix}opcua_tags.csv"
    out_json = out_dir / f"{prefix}opcua_tags.json"
    out_ns2 = out_dir / f"{prefix}ns2_tags.txt"

    print(f"[*] 正在连接 OPC UA 服务器: {url}")
    client = Client(url)
    client.session_timeout = args.session_timeout
    client.timeout = args.timeout

    try:
        await client.connect()
    except Exception as e:
        print(f"[连接失败] 无法连通 {url}: {e}", file=sys.stderr)
        print(
            "提示: 若使用 SSH 隧道，请确认隧道是否正常运行 (ps aux | grep ssh) 且远端内网服务正常运行。",
            file=sys.stderr,
        )
        sys.exit(1)

    print("[+] 连接成功！")
    try:
        ns = await client.get_namespace_array()
        print(f"[*] 命名空间列表: {json.dumps(ns, ensure_ascii=False)}")
    except Exception as e:
        print(f"[-] 获取命名空间列表异常（可忽略）: {e}")

    print(f"[*] 开始以 batch_size={args.batch} BFS 扫描 Objects 节点...")
    rows = await bfs(client, ua, args.batch)

    # 写入 CSV
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["tag"])
        w.writeheader()
        w.writerows(rows)

    # 写入 JSON
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    # 写入 ns=2 业务 tag 纯文本列表
    ns2 = [r["tag"] for r in rows if r["tag"].startswith("ns=2;")]
    with open(out_ns2, "w", encoding="utf-8") as f:
        f.write("\n".join(ns2) + ("\n" if ns2 else ""))

    var_count = sum(1 for r in rows if r.get("node_class") == "Variable")
    obj_count = sum(1 for r in rows if r.get("node_class") == "Object")

    print(f"[+] 扫描完成！共遍历节点: {len(rows)} (其中 Variable 业务点: {var_count}, Object 结构节点: {obj_count})")
    print(f"[+] ns=2 业务 tag 纯列表 ({len(ns2)} 点): {out_ns2}")
    print(f"[+] 完整结构 CSV 清单: {out_csv}")
    print(f"[+] 完整结构 JSON 清单: {out_json}")

    await client.disconnect()


def main():
    args = parse_args()
    if args.show_tunnel:
        print(TUNNEL_TEMPLATE)
        sys.exit(0)

    if not args.url:
        print_missing_url_help()
        sys.exit(1)

    asyncio.run(run_scan(args))


if __name__ == "__main__":
    main()
