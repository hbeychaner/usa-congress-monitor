"""Make stored amendments searchable by their sponsor again.

Without --write, only counts the amendments that need it. Changes nothing else.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdm.config import get_config
from cdm.store.amendment_sponsors import AmendmentSponsorRepair
from cdm.workers.operations import OperationsContainer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="store the sponsor IDs")
    args = parser.parse_args()
    repair = AmendmentSponsorRepair(OperationsContainer(get_config()).elastic_client)
    print(repair.run(write=args.write).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
