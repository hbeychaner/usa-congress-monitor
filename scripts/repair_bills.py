"""Queue a Congress.gov fetch for bills that the GovInfo bulk files do not supply."""

from __future__ import annotations

import argparse
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdm.config import get_config
from cdm.jobs.store import JobKind
from cdm.models.bills import BillType
from cdm.workers.operations import OperationsContainer
from cdm.workers.planners import BillRepairPlanner


class BillReference:
    """Turns an operator's bill name, such as ``hr1234``, into a canonical id."""

    _PATTERN = re.compile(r"([a-z]+)[ .-]?([1-9]\d*)", re.IGNORECASE)

    @classmethod
    def canonical_id(cls, congress: int, name: str) -> str:
        match = cls._PATTERN.fullmatch(name.strip())
        if match is None or match[1].upper() not in BillType.__members__:
            raise argparse.ArgumentTypeError(f"not a bill name: {name!r}")
        return f"bill:{congress}:{match[1].lower()}:{match[2]}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--congress", type=int, required=True)
    parser.add_argument(
        "bills",
        nargs="*",
        help="bills such as hr1234 or sjres5; omit to fetch every bill that is "
        "missing from the index or newer on Congress.gov",
    )
    args = parser.parse_args()
    try:
        bill_ids = [
            BillReference.canonical_id(args.congress, name) for name in args.bills
        ]
    except argparse.ArgumentTypeError as exc:
        parser.error(str(exc))
    payload = BillRepairPlanner().payload(args.congress, bill_ids, datetime.now(UTC))
    job = OperationsContainer(get_config()).job_submitter.submit(
        JobKind.INGEST.value, payload.to_json()
    )
    print(f"{job['id']}\t{job['status']}")


if __name__ == "__main__":
    main()
