from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.search_history import (
    SearchHistoryCreate,
    SearchHistoryItem,
    SearchHistoryListResponse,
)
from app.services.search_history_service import (
    clear_search_history,
    get_recent_searches,
    record_search,
)

router = APIRouter(prefix="/api/v1/search-history", tags=["search-history"])


@router.post("", response_model=SearchHistoryItem, status_code=status.HTTP_201_CREATED)
def create_search_history_endpoint(
    payload: SearchHistoryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SearchHistoryItem:
    try:
        entry = record_search(
            db,
            current_user,
            payload.query,
            source=payload.source,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return SearchHistoryItem.model_validate(entry)


@router.get("", response_model=SearchHistoryListResponse)
def list_search_history_endpoint(
    limit: int = Query(10, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SearchHistoryListResponse:
    items = get_recent_searches(db, current_user, limit=limit)
    return SearchHistoryListResponse(
        items=[SearchHistoryItem.model_validate(item) for item in items]
    )


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def clear_search_history_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    clear_search_history(db, current_user)
