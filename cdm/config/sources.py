"""Every data set the tracker keeps current, where it comes from and how often."""

from __future__ import annotations

from datetime import timedelta
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from cdm.config.schedules import ScheduleName


class SourceOrigin(StrEnum):
    GOVINFO = "GovInfo bulk files"
    VOTEVIEW = "Voteview files"
    CONGRESS_API = "Congress.gov API"
    LOCAL = "Computed from the index"


class DataSourceName(StrEnum):
    BILL_STATUS = "bill_status"
    BILL_SUMMARIES = "bill_summaries"
    BILL_TEXT = "bill_text"
    ROLL_CALLS = "roll_calls"
    COMMITTEES = "committees"
    COMMITTEE_MEETINGS = "committee_meetings"
    COMMITTEE_PRINTS = "committee_prints"
    LAWS = "laws"
    MEMBERS = "members"
    NOMINATIONS = "nominations"
    TREATIES = "treaties"
    AMENDMENTS = "amendments"
    HOUSE_COMMUNICATIONS = "house_communications"
    SENATE_COMMUNICATIONS = "senate_communications"
    HEARINGS = "hearings"
    COMMITTEE_REPORTS = "committee_reports"
    BOUND_RECORD = "bound_record"
    DAILY_RECORD = "daily_record"
    CRS_REPORTS = "crs_reports"
    CONGRESSES = "congresses"
    HOUSE_REQUIREMENTS = "house_requirements"
    HOUSE_VOTES = "house_votes"
    TOPICS = "topics"
    MEMBER_GRAPH = "member_graph"
    PARTY_PERSPECTIVES = "party_perspectives"


class WeeklyGroup(StrEnum):
    """API lists without a date filter, grouped so each night's work is similar."""

    AMENDMENTS = "amendments"
    HOUSE_COMMUNICATIONS = "house_communications"
    SENATE_COMMUNICATIONS = "senate_communications"
    HEARINGS_AND_REPORTS = "hearings_and_reports"
    RECORDS_AND_RESEARCH = "records_and_research"
    REFERENCE = "reference"


class DataSource(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: DataSourceName
    title: str
    origin: SourceOrigin
    schedule: ScheduleName
    # GovInfo collection, API resource or analytics job kind that supplies it.
    key: str
    overdue_after: timedelta
    group: WeeklyGroup | None = None
    # Earlier Congresses whose details are fetched once; the weekly lists lack them.
    details_since: int | None = None


_DAILY = timedelta(days=2)
_WEEKLY = timedelta(days=9)


def _bulk(name: DataSourceName, title: str, collection: str) -> DataSource:
    return DataSource(
        name=name, title=title, origin=SourceOrigin.GOVINFO,
        schedule=ScheduleName.GOVINFO_REFRESH, key=collection, overdue_after=_DAILY,
    )


def _daily(name: DataSourceName, title: str, resource: str) -> DataSource:
    return DataSource(
        name=name, title=title, origin=SourceOrigin.CONGRESS_API,
        schedule=ScheduleName.DAILY_INGEST, key=resource, overdue_after=_DAILY,
    )


def _weekly(
    name: DataSourceName, title: str, resource: str, group: WeeklyGroup,
    details_since: int | None = None,
) -> DataSource:
    return DataSource(
        name=name, title=title, origin=SourceOrigin.CONGRESS_API,
        schedule=ScheduleName.STATIC_REFRESH, key=resource, overdue_after=_WEEKLY,
        group=group, details_since=details_since,
    )


def _computed(name: DataSourceName, title: str, kind: str) -> DataSource:
    return DataSource(
        name=name, title=title, origin=SourceOrigin.LOCAL,
        schedule=ScheduleName.ANALYTICS_REBUILD, key=kind, overdue_after=_WEEKLY,
    )


DATA_SOURCES: tuple[DataSource, ...] = (
    _bulk(DataSourceName.BILL_STATUS, "Bills and actions", "BILLSTATUS"),
    _bulk(DataSourceName.BILL_SUMMARIES, "Bill summaries", "BILLSUM"),
    _bulk(DataSourceName.BILL_TEXT, "Bill text", "BILLS"),
    DataSource(
        name=DataSourceName.ROLL_CALLS, title="Roll-call votes",
        origin=SourceOrigin.VOTEVIEW, schedule=ScheduleName.VOTE_REFRESH,
        key="vote_refresh", overdue_after=_DAILY,
    ),
    _daily(DataSourceName.COMMITTEES, "Committees", "committee"),
    _daily(DataSourceName.COMMITTEE_MEETINGS, "Committee meetings", "committee_meeting"),
    _daily(DataSourceName.COMMITTEE_PRINTS, "Committee prints", "committee_print"),
    _daily(DataSourceName.LAWS, "Laws", "law"),
    _daily(DataSourceName.MEMBERS, "Members", "member"),
    _daily(DataSourceName.NOMINATIONS, "Nominations", "nomination"),
    _daily(DataSourceName.TREATIES, "Treaties", "treaty"),
    _weekly(
        DataSourceName.AMENDMENTS, "Amendments", "amendment", WeeklyGroup.AMENDMENTS
    ),
    _weekly(
        DataSourceName.HOUSE_COMMUNICATIONS, "House communications",
        "house_communication", WeeklyGroup.HOUSE_COMMUNICATIONS, details_since=114,
    ),
    _weekly(
        DataSourceName.SENATE_COMMUNICATIONS, "Senate communications",
        "senate_communication", WeeklyGroup.SENATE_COMMUNICATIONS, details_since=96,
    ),
    _weekly(
        DataSourceName.HEARINGS, "Hearings", "hearing", WeeklyGroup.HEARINGS_AND_REPORTS
    ),
    _weekly(
        DataSourceName.COMMITTEE_REPORTS, "Committee reports", "committee_report",
        WeeklyGroup.HEARINGS_AND_REPORTS,
    ),
    _weekly(
        DataSourceName.BOUND_RECORD, "Congressional Record (bound)",
        "bound_congressional_record", WeeklyGroup.RECORDS_AND_RESEARCH,
    ),
    _weekly(
        DataSourceName.DAILY_RECORD, "Congressional Record (daily)",
        "daily_congressional_record", WeeklyGroup.RECORDS_AND_RESEARCH,
    ),
    _weekly(
        DataSourceName.CRS_REPORTS, "CRS reports", "crsreport",
        WeeklyGroup.RECORDS_AND_RESEARCH,
    ),
    _weekly(
        DataSourceName.CONGRESSES, "Congresses and sessions", "congress",
        WeeklyGroup.REFERENCE,
    ),
    _weekly(
        DataSourceName.HOUSE_REQUIREMENTS, "House requirements", "house_requirement",
        WeeklyGroup.REFERENCE,
    ),
    _weekly(
        DataSourceName.HOUSE_VOTES, "House vote list", "house_vote", WeeklyGroup.REFERENCE
    ),
    _computed(DataSourceName.TOPICS, "Topics", "topic_training"),
    _computed(DataSourceName.MEMBER_GRAPH, "Member relationships", "member_graph"),
    _computed(DataSourceName.PARTY_PERSPECTIVES, "Party perspectives", "perspectives"),
)


class SourceCatalog:
    """Lookups over the data sources."""

    def __init__(self, sources: tuple[DataSource, ...] = DATA_SOURCES) -> None:
        self.sources = sources

    def scheduled_by(self, schedule: ScheduleName) -> list[DataSource]:
        return [source for source in self.sources if source.schedule is schedule]

    def in_group(self, group: WeeklyGroup) -> list[DataSource]:
        return [source for source in self.sources if source.group is group]
