"""FastAPI dependency providers backed by the process-wide container."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from cdm.backend.services.admin_service import AdminService
from cdm.backend.services.bill_chart import BillChartService
from cdm.backend.services.bill_counts import BillCountService
from cdm.backend.services.bill_export import BillExportService
from cdm.backend.services.bill_service import BillService
from cdm.backend.services.committee_service import CommitteeService
from cdm.backend.services.graph_service import GraphService
from cdm.backend.services.member_service import MemberService
from cdm.backend.services.member_ties import MemberTieService
from cdm.backend.services.neighborhood_service import NeighborhoodService
from cdm.backend.services.party_service import PartyService
from cdm.backend.services.relationship_service import RelationshipService
from cdm.backend.services.search_service import SearchService
from cdm.backend.services.similar_bill_service import SimilarBillService
from cdm.backend.services.state_service import StateService
from cdm.backend.services.subject_service import SubjectService
from cdm.backend.services.topic_neighborhood_service import TopicNeighborhoodService
from cdm.backend.services.topic_service import TopicService
from cdm.backend.services.vote_breakdown_service import VoteBreakdownService
from cdm.backend.services.vote_service import VoteService
from cdm.backup.status import BackupStatusService
from cdm.config import get_config
from cdm.container import Container
from cdm.coverage.service import CoverageService
from cdm.jobs.analytics import AnalyticsJobs
from cdm.jobs.freshness import SourceFreshnessService


@lru_cache
def get_container() -> Container:
    return Container(get_config())


ContainerDep = Annotated[Container, Depends(get_container)]


def get_analytics_jobs(container: ContainerDep) -> AnalyticsJobs:
    return container.analytics_jobs


AnalyticsJobsDep = Annotated[AnalyticsJobs, Depends(get_analytics_jobs)]


def get_similar_bill_service(container: ContainerDep) -> SimilarBillService:
    return container.similar_bill_service


def get_committee_service(container: ContainerDep) -> CommitteeService:
    return container.committee_service


def get_bill_count_service(container: ContainerDep) -> BillCountService:
    return container.bill_count_service


def get_bill_chart_service(container: ContainerDep) -> BillChartService:
    return container.bill_chart_service


def get_bill_export_service(container: ContainerDep) -> BillExportService:
    return container.bill_export_service


def get_member_tie_service(container: ContainerDep) -> MemberTieService:
    return container.member_tie_service


def get_bill_service(container: ContainerDep) -> BillService:
    return container.bill_service


def get_vote_service(container: ContainerDep) -> VoteService:
    return container.vote_service


def get_vote_breakdown_service(container: ContainerDep) -> VoteBreakdownService:
    return container.vote_breakdown_service


def get_state_service(container: ContainerDep) -> StateService:
    return container.state_service


def get_search_service(container: ContainerDep) -> SearchService:
    return container.search_service


def get_subject_service(container: ContainerDep) -> SubjectService:
    return container.subject_service


def get_admin_service(container: ContainerDep) -> AdminService:
    return container.admin_service


def get_source_freshness_service(container: ContainerDep) -> SourceFreshnessService:
    return container.source_freshness_service


def get_coverage_service(container: ContainerDep) -> CoverageService:
    return container.coverage_service


def get_backup_status_service(container: ContainerDep) -> BackupStatusService:
    return container.backup_status_service


def get_topic_service(container: ContainerDep) -> TopicService:
    return container.topic_service


def get_member_service(container: ContainerDep) -> MemberService:
    return container.member_service


def get_graph_service(container: ContainerDep) -> GraphService:
    return container.graph_service


def get_neighborhood_service(container: ContainerDep) -> NeighborhoodService:
    return container.neighborhood_service


def get_topic_neighborhood_service(container: ContainerDep) -> TopicNeighborhoodService:
    return container.topic_neighborhood_service


def get_party_service(container: ContainerDep) -> PartyService:
    return container.party_service


def get_relationship_service(container: ContainerDep) -> RelationshipService:
    return container.relationship_service


RelationshipServiceDep = Annotated[
    RelationshipService, Depends(get_relationship_service)
]
AdminServiceDep = Annotated[AdminService, Depends(get_admin_service)]
CoverageServiceDep = Annotated[CoverageService, Depends(get_coverage_service)]
SourceFreshnessServiceDep = Annotated[
    SourceFreshnessService, Depends(get_source_freshness_service)
]
BackupStatusServiceDep = Annotated[
    BackupStatusService, Depends(get_backup_status_service)
]
SimilarBillServiceDep = Annotated[SimilarBillService, Depends(get_similar_bill_service)]
CommitteeServiceDep = Annotated[CommitteeService, Depends(get_committee_service)]
BillCountServiceDep = Annotated[BillCountService, Depends(get_bill_count_service)]
BillChartServiceDep = Annotated[BillChartService, Depends(get_bill_chart_service)]
BillExportServiceDep = Annotated[BillExportService, Depends(get_bill_export_service)]
BillServiceDep = Annotated[BillService, Depends(get_bill_service)]
VoteServiceDep = Annotated[VoteService, Depends(get_vote_service)]
VoteBreakdownServiceDep = Annotated[
    VoteBreakdownService, Depends(get_vote_breakdown_service)
]
StateServiceDep = Annotated[StateService, Depends(get_state_service)]
SearchServiceDep = Annotated[SearchService, Depends(get_search_service)]
SubjectServiceDep = Annotated[SubjectService, Depends(get_subject_service)]
TopicServiceDep = Annotated[TopicService, Depends(get_topic_service)]
MemberServiceDep = Annotated[MemberService, Depends(get_member_service)]
MemberTieServiceDep = Annotated[MemberTieService, Depends(get_member_tie_service)]
GraphServiceDep = Annotated[GraphService, Depends(get_graph_service)]
NeighborhoodServiceDep = Annotated[
    NeighborhoodService, Depends(get_neighborhood_service)
]
TopicNeighborhoodServiceDep = Annotated[
    TopicNeighborhoodService, Depends(get_topic_neighborhood_service)
]
PartyServiceDep = Annotated[PartyService, Depends(get_party_service)]
