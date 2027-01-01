from fastapi import APIRouter

from cdm.backend.api.routes import bills
from cdm.backend.api.routes.admin import router as admin_router
from cdm.backend.api.routes.committees import router as committees_router
from cdm.backend.api.routes.graph import router as graph_router
from cdm.backend.api.routes.members import router as members_router
from cdm.backend.api.routes.parties import router as parties_router
from cdm.backend.api.routes.relationships import router as relationships_router
from cdm.backend.api.routes.search import router as search_router
from cdm.backend.api.routes.states import router as states_router
from cdm.backend.api.routes.subjects import router as subjects_router
from cdm.backend.api.routes.topics import router as topics_router
from cdm.backend.api.routes.votes import router as votes_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(admin_router)
api_router.include_router(states_router)
api_router.include_router(members_router)
api_router.include_router(search_router)
api_router.include_router(bills.router)
api_router.include_router(committees_router)
api_router.include_router(topics_router)
api_router.include_router(subjects_router)
api_router.include_router(graph_router)
api_router.include_router(parties_router)
api_router.include_router(votes_router)
api_router.include_router(relationships_router)
