"""Aggregated /api/v1 router for PROJECT Ω."""

from fastapi import APIRouter

from app.modules.admin.router import router as admin_router
from app.modules.agents.router import router as agents_router
from app.modules.audit.router import router as audit_router
from app.modules.auth.router import router as auth_router
from app.modules.chat.router import router as chat_router
from app.modules.documents.router import router as documents_router
from app.modules.experiments.router import router as experiments_router
from app.modules.knowledge_graph.router import router as knowledge_router
from app.modules.labs.router import router as labs_router
from app.modules.research.router import router as research_router
from app.modules.safety.router import router as safety_router
from app.modules.users.router import router as users_router

api_router = APIRouter()
api_router.include_router(admin_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(chat_router)
api_router.include_router(documents_router)
api_router.include_router(research_router)
api_router.include_router(agents_router)
api_router.include_router(experiments_router)
api_router.include_router(knowledge_router)
api_router.include_router(labs_router)
api_router.include_router(safety_router)
api_router.include_router(audit_router)
