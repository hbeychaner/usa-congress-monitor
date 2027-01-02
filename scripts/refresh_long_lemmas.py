"""Make the whole text of very long bills searchable.

Earlier versions lemmatized only the first 200,000 characters. Several runs can
share the work with --part and --parts. It is safe to repeat a run.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdm.config import get_config
from cdm.store.lemma_refresh import LemmaUpdater, LongTextLemmaRefresh
from cdm.utils.lemmatize import lemmatize_text
from cdm.workers.operations import OperationsContainer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--longer-than", type=int, default=200_000)
    parser.add_argument("--part", type=int, default=0)
    parser.add_argument("--parts", type=int, default=1)
    parser.add_argument("--after", default="", help="continue after this bill ID")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    logging.getLogger("elastic_transport").setLevel(logging.WARNING)
    client = OperationsContainer(get_config()).elastic_client
    refresh = LongTextLemmaRefresh(
        client, LemmaUpdater(client, lemmatize_text), logging.getLogger(__name__)
    )
    print(refresh.run(args.longer_than, args.part, args.parts, args.after).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
