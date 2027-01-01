"""Loads bill text from GovInfo's public pages, for years without bulk files."""

from __future__ import annotations

import html
import logging
import re
import xml.etree.ElementTree as ET
import zlib
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import ClassVar, Self

import requests
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk, scan
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import BLOB, Column, MetaData, String, Table, create_engine, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from cdm.config.app_config import BillTextPageConfig
from cdm.ingest.archive import JsonlRecordArchive
from cdm.ingest.govinfo import GovInfoParseError
from cdm.ingest.source_contract import SourceMetadata, SourceName
from cdm.jobs.payloads import IndexPayload
from cdm.store.create_only import MeasureType
from cdm.store.opensearch import read_alias, write_alias
from cdm.store.text_versions import PrintedVersion, TextVersionOrder
from cdm.utils.json_types import JsonObject
from cdm.utils.rate_limiter import TokenBucket

_LOGGER = logging.getLogger(__name__)
RESOURCE = "bill_text"


class BillTextVersion(BaseModel):
    """One published version of one bill."""

    model_config = ConfigDict(frozen=True)

    _PACKAGE: ClassVar[re.Pattern[str]] = re.compile(
        r"BILLS-(\d+)(hconres|sconres|hjres|sjres|hres|sres|hr|s)(\d+)([a-z]+\d?)"
    )

    congress: int
    measure: MeasureType
    number: int
    code: str

    @classmethod
    def parse(cls, package_id: str) -> Self | None:
        match = cls._PACKAGE.fullmatch(package_id)
        if match is None:
            return None
        return cls(
            congress=int(match[1]), measure=MeasureType(match[2]),
            number=int(match[3]), code=match[4],
        )

    @property
    def package_id(self) -> str:
        return f"BILLS-{self.congress}{self.measure}{self.number}{self.code}"

    @property
    def bill_id(self) -> str:
        return f"bill:{self.congress}:{self.measure}:{self.number}"


class BillTextList:
    """The versions GovInfo lists for the years of a Congress."""

    _LOCATION = "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
    _FIRST_YEAR = 1787

    def __init__(self, session: requests.Session, config: BillTextPageConfig) -> None:
        self._session = session
        self._config = config

    def latest(self, congress: int) -> dict[str, BillTextVersion]:
        """The latest version of every listed bill, by bill ID."""
        found: dict[str, BillTextVersion] = {}
        first = self._FIRST_YEAR + 2 * congress
        # Bills of a closing session are sometimes printed in the following January.
        for year in (first, first + 1, first + 2):
            for version in self._versions(year):
                if version.congress != congress:
                    continue
                current = found.get(version.bill_id)
                if current is None or self._order(version) > self._order(current):
                    found[version.bill_id] = version
        return found

    @staticmethod
    def _order(version: BillTextVersion) -> tuple[int, int, int]:
        return TextVersionOrder.key(version.code)

    def _versions(self, year: int) -> Iterator[BillTextVersion]:
        response = self._session.get(
            self._config.bill_text_list_url.format(year=year),
            timeout=self._config.bill_text_timeout,
        )
        if response.status_code == requests.codes.not_found:
            return
        response.raise_for_status()
        for location in ET.fromstring(response.content).iter(self._LOCATION):
            package_id = (location.text or "").rsplit("/", 1)[-1]
            version = BillTextVersion.parse(package_id)
            if version is None:
                _LOGGER.warning("Unrecognised bill text in the GovInfo list: %s", package_id)
                continue
            yield version


class BillTextPageParser:
    """Extracts the printed text and checks that it belongs to the bill."""

    VERSION = "govinfo-bill-page-v1"
    _BODY = re.compile(r"<pre>(.*)</pre>", re.DOTALL | re.IGNORECASE)
    _TAG = re.compile(r"</?[a-z][^<>]*>", re.IGNORECASE)
    _TITLE = re.compile(r"^\[([HS][A-Za-z. ]*?)\s*(\d+)\s", re.MULTILINE)
    _CONGRESS = re.compile(r"\[Congressional Bills (\d+)(?:st|nd|rd|th) Congress\]")

    def parse(self, page: bytes, version: BillTextVersion) -> str:
        match = self._BODY.search(page.decode("utf-8", errors="replace"))
        if match is None:
            raise GovInfoParseError(f"{version.package_id}: the page holds no bill text")
        text = html.unescape(self._TAG.sub("", match[1])).strip()
        congress, title = self._CONGRESS.search(text), self._TITLE.search(text)
        if congress is None or title is None:
            raise GovInfoParseError(f"{version.package_id}: the page has no bill heading")
        measure = re.sub(r"[^a-z]", "", title[1].lower())
        if (int(congress[1]), measure, int(title[2])) != (
            version.congress, version.measure, version.number,
        ):
            raise GovInfoParseError(
                f"{version.package_id}: the page is for {title[1]} {title[2]}"
            )
        return text


class StoredPage(BaseModel):
    package_id: str
    url: str
    fetched_at: datetime
    body: bytes


_PAGES = Table(
    "pages", MetaData(),
    Column("package_id", String, primary_key=True),
    Column("url", String, nullable=False),
    Column("fetched_at", String, nullable=False),
    Column("body", BLOB, nullable=False),
)


class BillTextPageStore:
    """Keeps every downloaded page, so an interrupted run never fetches it again."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._engine = create_engine(f"sqlite:///{path}", connect_args={"timeout": 60})
        _PAGES.metadata.create_all(self._engine)

    def known(self) -> set[str]:
        with self._engine.connect() as connection:
            return set(connection.execute(select(_PAGES.c.package_id)).scalars())

    def save(self, pages: Iterable[StoredPage]) -> None:
        rows = [
            {
                "package_id": page.package_id, "url": page.url,
                "fetched_at": page.fetched_at.isoformat(),
                "body": zlib.compress(page.body),
            }
            for page in pages
        ]
        if rows:
            with self._engine.begin() as connection:
                connection.execute(sqlite_insert(_PAGES).on_conflict_do_nothing(), rows)

    def get(self, package_id: str) -> StoredPage | None:
        with self._engine.connect() as connection:
            row = connection.execute(
                select(_PAGES).where(_PAGES.c.package_id == package_id)
            ).mappings().one_or_none()
        if row is None:
            return None
        return StoredPage(**{**row, "body": zlib.decompress(row["body"])})

    def close(self) -> None:
        self._engine.dispose()


class BillTextPageDownloader:
    """Fetches pages a few at a time, at a fixed polite rate."""

    _SAVE_EVERY = 100

    def __init__(
        self, session: requests.Session, limiter: TokenBucket, config: BillTextPageConfig
    ) -> None:
        self._session = session
        self._limiter = limiter
        self._config = config

    def fetch(
        self, versions: list[BillTextVersion], store: BillTextPageStore
    ) -> dict[str, str]:
        """Store the missing pages; return the reason for each that has none."""
        known = store.known()
        missing = [version for version in versions if version.package_id not in known]
        failures: dict[str, str] = {}
        with ThreadPoolExecutor(self._config.bill_text_concurrency) as pool:
            for start in range(0, len(missing), self._SAVE_EVERY):
                results = list(pool.map(self._page, missing[start : start + self._SAVE_EVERY]))
                store.save(page for page in results if isinstance(page, StoredPage))
                for result in results:
                    if isinstance(result, tuple):
                        failures[result[0]] = result[1]
                _LOGGER.info("Fetched %s of %s pages", start + len(results), len(missing))
        return failures

    def _page(self, version: BillTextVersion) -> StoredPage | tuple[str, str]:
        url = self._config.bill_text_page_url.format(package=version.package_id)
        self._limiter.acquire()
        # A missing page is redirected to a general one.
        response = self._session.get(
            url, timeout=self._config.bill_text_timeout, allow_redirects=False
        )
        if response.status_code != requests.codes.ok:
            return version.package_id, f"HTTP {response.status_code}"
        return StoredPage(
            package_id=version.package_id, url=url, fetched_at=datetime.now(UTC),
            body=response.content,
        )


class _StoredText(BaseModel):
    full_text: str = ""
    full_text_version_code: str = ""


class _StoredBill(BaseModel):
    id: str = Field(alias="_id")
    seq_no: int = Field(alias="_seq_no")
    primary_term: int = Field(alias="_primary_term")
    text: _StoredText = Field(alias="_source", default_factory=_StoredText)


class StoredBillText:
    """What the index holds: bills without text, and the version of the others."""

    _PAGE = 100

    def __init__(self, client: Elasticsearch) -> None:
        self._client = client

    def missing(self, congress: int) -> set[str]:
        """Bills that have no text."""
        query = self._bills(congress, must_not=["full_text_lemma"])
        return {bill.id for bill in self._scan(query, [])}

    def record_versions(self, congress: int) -> int:
        """Note the version of texts from the API, which alone are never replaced."""
        query = self._bills(
            congress, having=["full_text_lemma"], must_not=["full_text_version_rank"]
        )
        updated, _ = bulk(
            self._client, self._version_updates(query), raise_on_error=False,
            stats_only=True,
        )
        # The next question is answered from the index.
        self._client.indices.refresh(index=read_alias("bill"))
        return updated

    def outdated(
        self, congress: int, listed: Mapping[str, BillTextVersion]
    ) -> set[str]:
        """Bills whose stored text is an earlier version than the listed one."""
        query = self._bills(congress, having=["full_text_version_rank"])
        return {
            bill.id
            for bill in self._scan(query, ["full_text_version_code"])
            if (version := listed.get(bill.id)) is not None
            and TextVersionOrder.key(version.code)
            > TextVersionOrder.key(bill.text.full_text_version_code)
        }

    def _version_updates(self, query: JsonObject) -> Iterator[JsonObject]:
        for bill in self._scan(query, ["full_text"]):
            printed = PrintedVersion.read(bill.text.full_text)
            if printed is None:
                continue
            yield {
                "_op_type": "update", "_index": write_alias("bill"), "_id": bill.id,
                "if_seq_no": bill.seq_no, "if_primary_term": bill.primary_term,
                "doc": printed.model_dump(mode="json"),
            }

    def _scan(self, query: JsonObject, fields: Sequence[str]) -> Iterator[_StoredBill]:
        for hit in scan(
            self._client, index=read_alias("bill"), size=self._PAGE,
            query={"query": query, "_source": list(fields), "seq_no_primary_term": True},
        ):
            yield _StoredBill.model_validate(hit)

    @staticmethod
    def _bills(
        congress: int, having: Sequence[str] = (), must_not: Sequence[str] = ()
    ) -> JsonObject:
        return {
            "bool": {
                "filter": [
                    {"terms": {"source_type": ["bill", "law"]}},
                    {"term": {"congress": congress}},
                    *({"exists": {"field": name}} for name in having),
                ],
                "must_not": [{"exists": {"field": name}} for name in must_not],
            }
        }


class BillTextLoadReport(BaseModel):
    congress: int
    without_text: int
    not_listed: int
    versions_recorded: int = 0
    outdated: int = 0
    queued: int = 0
    rejected: dict[str, str] = Field(default_factory=dict)


class BillTextLoader:
    """Downloads missing text and hands it to the normal index jobs in batches."""

    def __init__(
        self,
        source: BillTextList,
        stored: StoredBillText,
        downloader: BillTextPageDownloader,
        parser: BillTextPageParser,
        config: BillTextPageConfig,
        submit: Callable[[IndexPayload], None],
    ) -> None:
        self._source = source
        self._stored = stored
        self._downloader = downloader
        self._parser = parser
        self._config = config
        self._submit = submit

    def load(self, congress: int, limit: int | None = None) -> BillTextLoadReport:
        listed = self._source.latest(congress)
        recorded = self._stored.record_versions(congress)
        missing = self._stored.missing(congress)
        outdated = self._stored.outdated(congress, listed)
        wanted = sorted((missing & listed.keys()) | outdated)
        versions = [listed[bill] for bill in wanted][:limit]
        report = BillTextLoadReport(
            congress=congress, without_text=len(missing),
            not_listed=len(missing - listed.keys()), versions_recorded=recorded,
            outdated=len(outdated),
        )
        root = self._config.bill_text_root / f"congress-{congress}"
        store = BillTextPageStore(root / "pages.sqlite3")
        try:
            report.rejected |= self._downloader.fetch(versions, store)
            self._queue(versions, store, root, report)
        finally:
            store.close()
        return report

    def _queue(
        self, versions: list[BillTextVersion], store: BillTextPageStore, root: Path,
        report: BillTextLoadReport,
    ) -> None:
        run = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        size = self._config.bill_text_batch
        for part, start in enumerate(range(0, len(versions), size), start=1):
            records = []
            for version in versions[start : start + size]:
                page = store.get(version.package_id)
                if page is None:
                    continue
                try:
                    records.append(self._record(version, page))
                except GovInfoParseError as exc:
                    report.rejected[version.package_id] = str(exc)
            if not records:
                continue
            archive = root / f"run-{run}-part-{part}"
            JsonlRecordArchive(archive, 1).write_many(RESOURCE, records)
            self._submit(
                IndexPayload(
                    stream=f"bill-text-pages:{report.congress}:{run}.{part}",
                    resource=RESOURCE, batch_size=len(records), preserve_raw=True,
                    expected_count=len(records), archive_root=str(archive),
                    archive_only=True, part=part,
                )
            )
            report.queued += len(records)

    def _record(self, version: BillTextVersion, page: StoredPage) -> JsonObject:
        return {
            "id": f"bill-text:{version.bill_id.removeprefix('bill:')}:{version.code}",
            "congress": version.congress,
            "number": str(version.number),
            "type": version.measure.value,
            "version_code": version.code,
            "full_text": self._parser.parse(page.body, version),
            "source_checked_at": page.fetched_at.isoformat(),
            "source_metadata": SourceMetadata(
                source=SourceName.BILLS, package_id=version.package_id,
                url=page.url, parser_version=self._parser.VERSION,
            ).model_dump(mode="json", exclude_none=True),
        }
