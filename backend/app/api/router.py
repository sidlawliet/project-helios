from fastapi import APIRouter
from app.api import repositories, analysis, files, reports

api_router = APIRouter()
api_router.include_router(repositories.router, prefix="/repositories", tags=["repositories"])
api_router.include_router(analysis.router, prefix="/analyses", tags=["analyses"])
api_router.include_router(files.router, prefix="/repositories/{repo_id}/files", tags=["files"])
api_router.include_router(reports.router, prefix="/analyses/{analysis_id}/reports", tags=["reports"])
