from fastapi import APIRouter

from app.models.schemas import StatsData, StatsResponse
from app.services.dynamo_service import get_dynamo_service

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("", response_model=StatsResponse)
async def get_stats() -> StatsResponse:
    """
    Get file sharing statistics.

    Returns aggregate statistics including:
    - Total file counts by status
    - Total downloads and storage used
    - Top downloaded files
    - Recent uploads
    """
    dynamo = get_dynamo_service()
    stats = dynamo.get_stats()

    return StatsResponse(
        data=StatsData(
            total_files=stats["total_files"],
            active_files=stats["active_files"],
            pending_files=stats["pending_files"],
            expired_files=stats["expired_files"],
            deleted_files=stats["deleted_files"],
            total_downloads=stats["total_downloads"],
            total_size_bytes=stats["total_size_bytes"],
            top_downloads=stats["top_downloads"],
            recent_uploads=stats["recent_uploads"],
        )
    )
