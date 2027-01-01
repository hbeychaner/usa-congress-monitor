"""Load missing or outdated bill text from GovInfo's public pages, one Congress at a time.

Pages already downloaded are never fetched again, so an interrupted run can be
repeated. Only bills without the latest text are changed.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdm.config import get_config
from cdm.jobs.payloads import IndexPayload
from cdm.jobs.store import JobKind
from cdm.workers.operations import OperationsContainer


class IndexNow:
    """Runs each index job here, without waiting for the shared worker."""

    def __init__(self, container: OperationsContainer, *, queue: bool) -> None:
        self._container = container
        self._queue = queue

    def __call__(self, payload: IndexPayload) -> None:
        job = self._container.job_submitter.submit(
            JobKind.INDEX, payload.to_json(), dispatch=self._queue
        )
        if not self._queue:
            self._container.index_runner.run(job["id"])
            logging.getLogger(__name__).info("Indexed %s bills", payload.expected_count)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--congress", type=int, required=True)
    parser.add_argument("--limit", type=int, help="load only this many bills")
    parser.add_argument(
        "--queue", action="store_true", help="leave indexing to the worker"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    logging.getLogger("elastic_transport").setLevel(logging.WARNING)
    container = OperationsContainer(get_config())
    loader = container.bill_text_loader(IndexNow(container, queue=args.queue))
    print(loader.load(args.congress, args.limit).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
