from typing import Annotated

from fastapi import APIRouter, Query, status

from cdm.backend.dependencies import (
    BillChartServiceDep,
    BillCountServiceDep,
    BillExportServiceDep,
    BillServiceDep,
    SimilarBillServiceDep,
    TopicServiceDep,
    VoteServiceDep,
)
from cdm.backend.streaming import FileStream
from cdm.contracts.api import (
    BillDetailResponse,
    BillScanResponse,
    BillsResponse,
    BillTopicsResponse,
    BillVotesResponse,
    ErrorResponse,
    SimilarBillsResponse,
)
from cdm.contracts.bill_chart import BillChartQuery, BillChartResponse
from cdm.contracts.bill_counts import BillCountsResponse
from cdm.contracts.bill_export import BillExportQuery
from cdm.contracts.bill_filters import BillCountsQuery, BillListQuery, BillScanQuery

router = APIRouter(prefix="/bills", tags=["bills"])


@router.get("/recent", response_model=BillsResponse)
def recent_bills(
    service: BillServiceDep, query: Annotated[BillListQuery, Query()]
) -> BillsResponse:
    """Bills that match the text and every filter."""
    return service.list_bills(query)


@router.get(
    "/scan", response_model=BillScanResponse, responses={410: {"model": ErrorResponse}}
)
def scan_bills(
    service: BillServiceDep, query: Annotated[BillScanQuery, Query()]
) -> BillScanResponse:
    """All bills of a search, however many, in parts. Repeat with next_cursor until empty."""
    return service.scan(query)


@router.get(
    "/export", response_class=FileStream, status_code=status.HTTP_200_OK,
    responses={200: {"content": {"text/csv": {}, "application/x-ndjson": {}}}},
)
def export_bills(
    service: BillExportServiceDep, query: Annotated[BillExportQuery, Query()]
) -> FileStream:
    """All bills of a search as a file. A complete file ends with a line that says so."""
    file, parts = service.export(query)
    return FileStream(parts, name=file.name, media_type=file.media_type)


@router.get("/counts", response_model=BillCountsResponse)
def bill_counts(
    service: BillCountServiceDep, query: Annotated[BillCountsQuery, Query()]
) -> BillCountsResponse:
    """How the matching bills divide by the most frequent values of each filter."""
    return service.count(query)


@router.get("/chart", response_model=BillChartResponse)
def bill_chart(
    service: BillChartServiceDep, query: Annotated[BillChartQuery, Query()]
) -> BillChartResponse:
    """The matching bills by year, Congress, party, committee and more, for one chart."""
    return service.chart(query)


@router.get(
    "/{bill_id}",
    response_model=BillDetailResponse,
    responses={404: {"model": ErrorResponse}},
)
def bill_detail(bill_id: str, service: BillServiceDep) -> BillDetailResponse:
    return service.get(bill_id)


@router.get("/{bill_id}/votes", response_model=BillVotesResponse)
def bill_votes(bill_id: str, service: VoteServiceDep) -> BillVotesResponse:
    return service.for_bill(bill_id)


@router.get("/{bill_id}/topics", response_model=BillTopicsResponse)
def bill_topics(bill_id: str, service: TopicServiceDep) -> BillTopicsResponse:
    return service.get_bill_topics(bill_id)


@router.get("/{bill_id}/similar", response_model=SimilarBillsResponse)
def similar_bills(
    bill_id: str,
    service: SimilarBillServiceDep,
    limit: int = Query(default=10, ge=1, le=50),
) -> SimilarBillsResponse:
    return service.similar(bill_id, limit)
