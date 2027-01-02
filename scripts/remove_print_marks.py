"""Make struck-out passages and phrases with quotes searchable in bills stored earlier.

It is safe to stop and repeat a run: only bills that still contain marks are changed.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdm.config import get_config
from cdm.store.lemma_refresh import LemmaUpdater
from cdm.store.print_mark_repair import PrintMarkRepair
from cdm.utils.lemmatize import lemmatize_text
from cdm.workers.operations import OperationsContainer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=1000, help="bills with quotes to clean")
    parser.add_argument("--per-second", type=float, default=50.0)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    logging.getLogger("elastic_transport").setLevel(logging.WARNING)
    client = OperationsContainer(get_config()).elastic_client
    repair = PrintMarkRepair(
        client, LemmaUpdater(client, lemmatize_text), logging.getLogger(__name__)
    )
    print(repair.recompute_struck_text().model_dump_json(indent=2))
    print(repair.drop_quote_marks(args.limit, args.per_second).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
