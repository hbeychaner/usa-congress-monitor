"""Loading bill text from single GovInfo pages."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from cdm.config.app_config import BillTextPageConfig
from cdm.ingest.archive import JsonlRecordArchive
from cdm.ingest.bill_text_pages import (
    BillTextList,
    BillTextLoader,
    BillTextPageDownloader,
    BillTextPageParser,
    BillTextVersion,
    MissingBillText,
)
from cdm.ingest.govinfo import GovInfoParseError
from cdm.jobs.payloads import IndexPayload
from cdm.store.text_versions import TextVersionOrder
from cdm.utils.rate_limiter import TokenBucket

# Every code GovInfo lists for 2003 to 2012, reprints removed.
LISTED_CODES = ["ih", "is", "eh", "rh", "rs", "rfs", "enr", "ats", "es", "pcs", "rds", "rfh", "eas", "cps", "eah", "ath", "pp", "rcs", "cph", "lth", "ris", "cds", "hds", "rth", "rch", "as", "rts", "rih", "cdh", "rhuc", "lts", "ash", "ips", "fph", "iph"]


def page(title: str, body: str = "To amend &lt;the&gt; Act &amp; more.") -> bytes:
    return (
        "<html><body><pre>\n[Congressional Bills 109th Congress]\n"
        "[From the U.S. Government Publishing Office]\n"
        f"[{title} Introduced in House (IH)]\n\n{body}\n</pre></body></html>"
    ).encode()


def version(package_id: str) -> BillTextVersion:
    parsed = BillTextVersion.parse(package_id)
    assert parsed is not None
    return parsed


class FakeGovInfo:
    """Serves one yearly list and the pages of its bills."""

    def __init__(self, packages: dict[str, bytes | int]) -> None:
        self.packages = packages
        self.requests: list[str] = []

    def get(self, url: str, **_: object) -> Mock:
        self.requests.append(url)
        if "sitemap" in url:
            body = "".join(
                f"<url><loc>https://www.govinfo.gov/app/details/{name}</loc></url>"
                for name in self.packages
            )
            content: bytes | int = (
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                f"{body}</urlset>"
            ).encode() if "2005" in url else 404
        else:
            content = self.packages[url.rsplit("/", 1)[-1].removesuffix(".htm")]
        response = Mock(spec=requests.Response)
        response.status_code = content if isinstance(content, int) else 200
        response.content = content if isinstance(content, bytes) else b""
        return response


def test_every_listed_version_code_has_a_stage() -> None:
    assert [code for code in LISTED_CODES if not TextVersionOrder.is_known(code)] == []
    assert TextVersionOrder.rank("zz") == TextVersionOrder.INTRODUCED


@pytest.mark.parametrize(
    ("earlier", "later"),
    [
        ("ih", "rh"), ("is", "ats"), ("rh", "eh"), ("eah", "enr"), ("rs", "rs2"),
        ("eas2", "eh"), ("rfs", "eh"), ("pcs", "es"), ("rh", "rfs"), ("ih", "rhuc"),
    ],
)
def test_later_versions_win(earlier: str, later: str) -> None:
    assert TextVersionOrder.key(earlier) < TextVersionOrder.key(later)


def test_package_names_are_split_correctly() -> None:
    parsed = version("BILLS-109hconres10ih")
    assert (parsed.bill_id, parsed.code) == ("bill:109:hconres:10", "ih")
    assert parsed.package_id == "BILLS-109hconres10ih"
    assert BillTextVersion.parse("BILLS-108hr10v1rh") is None


def test_text_is_plain_and_belongs_to_the_bill() -> None:
    text = BillTextPageParser().parse(page("H.R. 1000"), version("BILLS-109hr1000ih"))
    assert text.startswith("[Congressional Bills 109th Congress]")
    assert text.endswith("To amend <the> Act & more.")


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        (page("H.R. 1001"), "for H.R. 1001"),
        (page("H. Res. 1000"), "for H. Res. 1000"),
        (b"<html><body>Service unavailable</body></html>", "no bill text"),
        (b"<pre>Maintenance tonight</pre>", "no bill heading"),
    ],
)
def test_wrong_pages_are_rejected(content: bytes, reason: str) -> None:
    with pytest.raises(GovInfoParseError, match=reason):
        BillTextPageParser().parse(content, version("BILLS-109hr1000ih"))


def test_a_run_loads_only_missing_bills_and_resumes(tmp_path: Path) -> None:
    source = FakeGovInfo(
        {
            "BILLS-109hr1ih": page("H.R. 1"), "BILLS-109hr1enr": page("H.R. 1", "Final"),
            "BILLS-109hr2ih": page("H.R. 2"), "BILLS-109hr3ih": 302,
            "BILLS-109hr4ih": page("H.R. 9"), "BILLS-108hr5ih": page("H.R. 5"),
        }
    )
    config = BillTextPageConfig(bill_text_root=tmp_path, bill_text_concurrency=1)
    missing = Mock(spec=MissingBillText)
    missing.bill_ids.return_value = {f"bill:109:hr:{number}" for number in (1, 3, 4, 7)}
    submitted: list[IndexPayload] = []
    loader = BillTextLoader(
        BillTextList(source, config),  # type: ignore[arg-type]
        missing,
        BillTextPageDownloader(source, TokenBucket(1e9), config),  # type: ignore[arg-type]
        BillTextPageParser(), config, submitted.append,
    )
    report = loader.load(109)
    assert (report.without_text, report.not_listed, report.queued) == (4, 1, 1)
    assert report.rejected["BILLS-109hr3ih"] == "HTTP 302"
    assert "H.R. 9" in report.rejected["BILLS-109hr4ih"]
    payload = submitted[0]
    assert (payload.archive_only, payload.expected_count) == (True, 1)
    (record,) = JsonlRecordArchive(Path(payload.archive_root or ""), 1).records("bill_text")
    assert record["id"] == "bill-text:109:hr:1:enr"
    assert str(record["full_text"]).endswith("Final")

    source.requests.clear()
    loader.load(109)
    fetched = [url for url in source.requests if "sitemap" not in url]
    assert [url.rsplit("/", 1)[-1] for url in fetched] == ["BILLS-109hr3ih.htm"]
