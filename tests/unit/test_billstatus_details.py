"""BILLSTATUS action and title details, and how they merge with API records."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast

from cdm.config.bill_lists import BillListPolicy
from cdm.ingest.govinfo import GovInfoBillStatusParser, GovInfoPackage
from cdm.store.bill_merge import BillMerger
from cdm.utils.json_types import JsonObject

XML = """
<billStatus><bill>
  <updateDate>2026-12-01T00:00:00Z</updateDate><title>A title</title>
  <actions>
    <item><actionDate>2026-11-02</actionDate><actionTime>13:45:00</actionTime>
      <text>On passage Passed.</text><type>Floor</type><actionCode>H37100</actionCode>
      <sourceSystem><code>2</code><name>House floor actions</name></sourceSystem>
      <committees><item><systemCode>hsju00</systemCode><name>Judiciary</name></item></committees>
      <recordedVotes><recordedVote><rollNumber>9</rollNumber><chamber>House</chamber>
        <congress>119</congress><sessionNumber>1</sessionNumber>
        <date>2026-11-02T13:45:00Z</date><url>https://clerk.house.gov/roll009.xml</url>
      </recordedVote></recordedVotes></item>
    <item><actionDate>2026-01-03</actionDate><text>Introduced in House</text>
      <type>IntroReferral</type><actionCode>Intro-H</actionCode>
      <sourceSystem><code>9</code><name>Library of Congress</name></sourceSystem></item>
    <item><actionDate>2026-01-03</actionDate><text>Introduced in House</text>
      <type>IntroReferral</type><actionCode>1000</actionCode>
      <sourceSystem><code>9</code><name>Library of Congress</name></sourceSystem></item>
    <item><actionDate>2026-01-02</actionDate><text>Senate step</text>
      <sourceSystem><name>Senate</name></sourceSystem></item>
  </actions>
  <titles><item><titleType>Short Title</titleType><titleTypeCode>101</titleTypeCode>
    <title>Short</title><updateDate>2026-01-30T10:53:17Z</updateDate>
    <billTextVersionName>Introduced in House</billTextVersionName>
    <billTextVersionCode>IH</billTextVersionCode></item></titles>
  <sponsors><item><bioguideId>A1</bioguideId><isByRequest>Y</isByRequest></item></sponsors>
  <relatedBills><item><title>Other</title><congress>119</congress><number>7</number>
    <type>S</type><latestAction><actionDate>2026-02-01</actionDate><text>Referred</text>
    </latestAction></item></relatedBills>
</bill></billStatus>
"""


class TestBillStatusDetails:
    @staticmethod
    def record() -> JsonObject:
        package = GovInfoPackage(
            package_id="BILLSTATUS-119hr1", collection="BILLSTATUS", congress=119,
            measure_type="hr", url="https://example.invalid/BILLSTATUS-119hr1.xml",
        )
        return GovInfoBillStatusParser().parse(XML, package)

    def test_action_keeps_every_published_detail(self) -> None:
        actions = cast("list[JsonObject]", self.record()["actions"])
        assert actions[0] == {
            "action_date": "2026-11-02",
            "action_time": "2026-11-02T13:45:00",
            "text": "On passage Passed.",
            "type": "Floor",
            "action_code": "H37100",
            "source_system": {"code": 2, "name": "House floor actions"},
            "committees": [{"system_code": "hsju00", "name": "Judiciary"}],
            "recorded_votes": [
                {
                    "roll_number": 9, "chamber": "House", "congress": 119,
                    "session_number": 1, "date": "2026-11-02T13:45:00Z",
                    "url": "https://clerk.house.gov/roll009.xml",
                }
            ],
        }
        assert actions[3]["source_system"] == {"name": "Senate"}

    def test_titles_sponsors_and_related_bills_keep_their_details(self) -> None:
        record = self.record()
        assert record["titles"] == [
            {
                "type": "Short Title", "title": "Short", "version_code": "IH",
                "title_type_code": 101, "update_date": "2026-01-30T10:53:17Z",
                "bill_text_version_name": "Introduced in House",
            }
        ]
        assert cast("list[JsonObject]", record["sponsors"])[0]["is_by_request"] == "Y"
        related = cast("list[JsonObject]", record["related_bills"])[0]
        assert related["latest_action"] == {
            "action_date": "2026-02-01", "text": "Referred",
        }

    def test_latest_action_fallback_stays_a_date_and_text(self) -> None:
        assert self.record()["latest_action"] == {
            "action_date": "2026-01-02", "text": "Senate step",
        }

    def test_api_copies_of_the_same_actions_are_not_repeated(self) -> None:
        record = self.record()
        actions = cast("list[JsonObject]", record["actions"])
        stored: JsonObject = {
            "id": "bill:119:hr:1",
            "actions": [
                {**action, "action_date": f"{action['action_date']}T00:00:00"}
                for action in actions
            ],
        }
        incoming: JsonObject = {
            "id": "bill:119:hr:1",
            "actions": record["actions"],
            "applied_snapshot": {
                "source": "govinfo:billstatus",
                "version": datetime(2026, 12, 1, tzinfo=UTC).isoformat(),
                "complete_fields": ["actions"],
            },
        }
        merger = BillMerger(BillListPolicy())
        once = merger.merge(stored, incoming)
        merged = cast("list[JsonObject]", once["actions"])
        assert [action.get("action_code") for action in merged] == [
            "H37100", "Intro-H", "1000", None,
        ]
        assert merger.merge(once, incoming) == once
