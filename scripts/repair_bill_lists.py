"""Combine repeated list entries in stored bills; previews unless --apply is given.

Usage:
    uv run python scripts/repair_bill_lists.py
    uv run python scripts/repair_bill_lists.py --apply --backup data/bill-lists.jsonl.gz
    uv run python scripts/repair_bill_lists.py --restore data/bill-lists.jsonl.gz
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdm.config import get_config
from cdm.container import Container
from cdm.store.opensearch import read_alias


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", default=read_alias("bill"))
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--apply", action="store_true", help="write the repair")
    action.add_argument("--restore", type=Path, help="undo a repair from its backup")
    parser.add_argument(
        "--backup", type=Path, help="new file for the replaced values (with --apply)"
    )
    args = parser.parse_args()
    if args.apply != (args.backup is not None):
        parser.error("--apply and --backup must be used together")

    repair = Container(get_config()).bill_list_repair
    if args.restore is not None:
        print(repair.restore(args.restore).model_dump_json(indent=2))
    elif args.apply:
        print(repair.apply(args.index, args.backup).model_dump_json(indent=2))
    else:
        print(repair.preview(args.index).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
