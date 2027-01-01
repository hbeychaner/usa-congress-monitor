"""Ingest Voteview roll calls (both chambers) into the rollcall index.

Usage:
    uv run python scripts/ingest_votes.py                  # 113th through current
    uv run python scripts/ingest_votes.py --congress 119 --refresh
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdm.config import get_config
from cdm.container import Container
from cdm.ingest.motion_texts import BillActionMotionTexts
from cdm.ingest.vote_classes import VoteClassifier
from cdm.ingest.voteview import (
    FIRST_CONGRESS,
    VoteIngestor,
    VoteviewClient,
)
from cdm.store.index_manager import IndexManager
from cdm.utils.congress_calendar import CongressCalendar


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--congress", type=int, action="append")
    parser.add_argument("--refresh", action="store_true", help="Re-download the CSVs")
    args = parser.parse_args()

    config = get_config()
    client = Container(config).elastic_client
    indexes = IndexManager(client)
    indexes.create("rollcall")
    indexes.update("rollcall")
    ingestor = VoteIngestor(
        client,
        VoteviewClient(config.voteview.voteview_cache_dir),
        VoteClassifier(BillActionMotionTexts(client)),
    )
    current = CongressCalendar.current(datetime.now(UTC).date())
    congresses = args.congress or range(FIRST_CONGRESS, current + 1)
    for congress, count in ingestor.ingest_range(
        congresses, refresh=args.refresh
    ).items():
        print(f"congress {congress}: {count} roll calls")


if __name__ == "__main__":
    main()
