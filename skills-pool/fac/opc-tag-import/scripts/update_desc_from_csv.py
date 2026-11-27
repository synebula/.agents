#!/usr/bin/env python3
"""Generate SQL to backfill tag.desc from an iFIX CSV export (GBK-encoded).

Usage:
  update_desc_from_csv.py <csv> --server-id N [--encoding gbk]

Matches CSV "Tag Name" against tag.id suffix (".<TagName>") for the given server.
Prints UPDATE SQL to stdout; pipe it into psql on ems.ht.
"""
import argparse
import csv
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--server-id", type=int, required=True)
    ap.add_argument("--encoding", default="gbk")
    args = ap.parse_args()

    out = []
    with open(args.csv, encoding=args.encoding) as f:
        reader = csv.DictReader(f)
        for row in reader:
            tagname = row["Tag Name"].strip()
            desc = row["Description"].strip()
            desc_safe = desc.replace("'", "''")
            out.append(f"UPDATE public.tag SET \"desc\" = '{desc_safe}' "
                       f"WHERE id LIKE '%.{tagname}' AND server = {args.server_id};")
    if not out:
        print("-- no rows", file=sys.stderr)
        sys.exit(1)
    print("\n".join(out) + "\n")
    print(f"-- {len(out)} updates", file=sys.stderr)


if __name__ == "__main__":
    main()
