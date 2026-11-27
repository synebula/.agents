#!/usr/bin/env python3
"""Generate SQL to register an OPC server and import tag list into the haitang AMS DB.

Usage:
  import_tags.py <tagfile> --server-id N --server-name NAME --master-url URL [--desc DESC]

Input file lines: "ns=2;s=<full_path>" (optional tab-prefixed line numbers are stripped).
Prints SQL to stdout; pipe it into psql on ems.ht.
"""
import argparse
import sys


def parse_tags(path):
    tags = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            tag = line.split("\t", 1)[-1].strip()
            if tag.startswith("ns=2;s="):
                tags.append((tag.replace("ns=2;s=", ""), tag))
    return tags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tagfile")
    ap.add_argument("--server-id", type=int, required=True)
    ap.add_argument("--server-name", required=True)
    ap.add_argument("--master-url", required=True)
    ap.add_argument("--desc", default="")
    ap.add_argument("--server-desc", default="")
    args = ap.parse_args()

    tags = parse_tags(args.tagfile)
    if not tags:
        print("-- no tags found", file=sys.stderr)
        sys.exit(1)

    print(f"INSERT INTO public.server (id, name, master_url, status, \"user\", password, \"desc\") "
          f"VALUES ({args.server_id}, '{args.server_name}', '{args.master_url}', 1, '', '', "
          f"'{args.server_desc}');")
    vals = []
    for tag_id, addr in tags:
        vals.append(f"('{tag_id}', '{addr}', '{tag_id}', {args.server_id}, 1)")
    print("INSERT INTO public.tag (id, address, \"desc\", server, status) VALUES")
    print(",\n".join(vals) + ";")
    print(f"-- {len(tags)} tags", file=sys.stderr)


if __name__ == "__main__":
    main()
