"""Discover and optionally queue durable GovInfo package jobs for one Congress."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdm.config import get_config
from cdm.ingest.govinfo import GovInfoDiscovery
from cdm.jobs.store import JobKind
from cdm.store.index_manager import IndexManager
from cdm.workers.operations import OperationsContainer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--congress", type=int, required=True)
    parser.add_argument("--outdir", default="data/full_history/govinfo")
    parser.add_argument("--queue", action="store_true")
    parser.add_argument(
        "--collections",
        default="BILLSTATUS,BILLSUM,BILLS",
        help="comma-separated GovInfo collections (BILLSUM/BILLS start at the 113th)",
    )
    parser.add_argument(
        "--staging-version",
        type=int,
        default=None,
        help="write to a versioned staging index; omit to merge into the live alias",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="replace complete normalized documents instead of sparse-merging bills",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=25,
        help="package jobs per durable worker task (default: 25)",
    )
    parser.add_argument(
        "--no-batch",
        action="store_true",
        help="dispatch one Celery task per package instead of durable batches",
    )
    parser.add_argument(
        "--xml-packages",
        action="store_true",
        help="discover individual XML files for BILLSTATUS/BILLSUM instead of bulk ZIP archives",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="process only files not yet read by the current parser, like the daily refresh",
    )
    args = parser.parse_args()

    if args.refresh and (
        args.xml_packages or args.replace or args.staging_version is not None
    ):
        parser.error("--refresh works only on ZIPs merged into the live index")
    if args.batch_size < 1:
        parser.error("--batch-size must be positive")

    collections = tuple(
        c.strip().upper() for c in args.collections.split(",") if c.strip()
    )
    packages = GovInfoDiscovery().list_congress_packages(
        args.congress, collections=collections, prefer_zip=not args.xml_packages
    )
    counts = Counter(package.collection for package in packages)
    print(f"Congress {args.congress}: {len(packages)} packages")
    for collection in sorted(counts):
        print(f"  {collection}: {counts[collection]}")
    if not args.queue:
        print("Dry run: pass --queue to create durable package jobs.")
        return

    container = OperationsContainer(get_config())
    target_index = None
    if args.staging_version is not None:
        target_index = IndexManager(container.elastic_client).create_versioned(
            "legislation", args.staging_version
        )
    submitter = container.job_submitter

    refresh = (
        {"refresh_date": datetime.now(UTC).date().isoformat()} if args.refresh else {}
    )
    package_jobs = []
    for package in packages:
        package_jobs.append(
            submitter.submit(
                JobKind.GOVINFO_BULK.value,
                {
                    "collection": package.collection,
                    "congress": package.congress,
                    "measure_type": package.measure_type,
                    "package_id": package.package_id,
                    "url": package.url,
                    "session": package.session,
                    "version_code": package.version_code,
                    "outdir": args.outdir,
                    "target_index": target_index,
                    "replace": args.replace,
                    **refresh,
                },
                dispatch_existing=False,
                dispatch=args.no_batch,
            )
        )

    if args.no_batch:
        for job in package_jobs:
            print(f"{job['id']}\t{job['status']}")
        return

    for offset in range(0, len(package_jobs), args.batch_size):
        batch_jobs = package_jobs[offset : offset + args.batch_size]
        batch = submitter.submit(
            JobKind.GOVINFO_BULK_BATCH.value,
            {
                "job_ids": [job["id"] for job in batch_jobs],
                "batch_size": len(batch_jobs),
            },
        )
        print(f"{batch['id']}\t{batch['status']}\tpackages={len(batch_jobs)}")


if __name__ == "__main__":
    main()
