"""Store the cosponsors and actions of amendments from the downloaded bill files.

Without --write, only counts them. Changes no other field. The daily refresh does
the same for every bill file that changes.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdm.config import get_config
from cdm.ingest.stored_amendments import StoredAmendmentLoader
from cdm.store.index_manager import IndexManager
from cdm.workers.operations import OperationsContainer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--congress", type=int, required=True)
    parser.add_argument("--write", action="store_true", help="store the details")
    args = parser.parse_args()
    config = get_config()
    client = OperationsContainer(config).elastic_client
    if args.write:
        IndexManager(client).update("amendment")
    loader = StoredAmendmentLoader(client, config.govinfo.govinfo_archive_root)
    print(loader.load(args.congress, write=args.write).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
