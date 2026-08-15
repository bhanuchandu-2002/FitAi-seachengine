from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_admin_user, get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.admin import (
    AdminIngestionResponse,
    AdminStatsResponse,
    AdminUserListResponse,
    AdminUserResponse,
    AdminUserUpdate,
)
from app.schemas.ingestion import IngestionSummary
from app.services.admin_service import (
    AdminUserNotFoundError,
    SelfDemotionError,
    get_admin_stats,
    list_users,
    update_user_admin_status,
)
from app.services.ingestion.dummyjson_adapter import (
    DummyJSONInvalidResponseError,
    DummyJSONNetworkError,
    DummyJSONProductAdapter,
    DummyJSONTimeoutError,
)
from app.services.ingestion.ingestion_service import ingest_products
from app.services.ingestion.json_adapter import JSONProductAdapter
from app.services.ingestion.mock_adapter import MockProductAdapter

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


def _to_ingestion_response(summary: IngestionSummary, source: str) -> AdminIngestionResponse:
    return AdminIngestionResponse(
        source=source,
        created=summary.created,
        updated=summary.updated,
        total=summary.received,
    )


@router.get("/stats", response_model=AdminStatsResponse)
def admin_stats_endpoint(
    _: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
) -> AdminStatsResponse:
    return get_admin_stats(db)


@router.get("/users", response_model=AdminUserListResponse)
def admin_list_users_endpoint(
    _: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
) -> AdminUserListResponse:
    return list_users(db, page=page, page_size=page_size, search=search)


@router.patch("/users/{user_id}", response_model=AdminUserResponse)
def admin_update_user_endpoint(
    user_id: UUID,
    payload: AdminUserUpdate,
    current_admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
) -> AdminUserResponse:
    try:
        user = update_user_admin_status(
            db,
            user_id=user_id,
            is_admin=payload.is_admin,
            acting_admin=current_admin,
        )
    except SelfDemotionError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove your own admin access",
        ) from None
    except AdminUserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        ) from None

    return AdminUserResponse(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        is_admin=user.is_admin,
        is_verified=user.is_verified,
        created_at=user.created_at.isoformat(),
    )


@router.post("/ingestion/mock", response_model=AdminIngestionResponse)
def admin_ingest_mock(
    _: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
) -> AdminIngestionResponse:
    adapter = MockProductAdapter()
    products = adapter.fetch_products()
    summary = ingest_products(db, products, source=adapter.source_name)
    return _to_ingestion_response(summary, adapter.source_name)


@router.post("/ingestion/local", response_model=AdminIngestionResponse)
def admin_ingest_local(
    _: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
) -> AdminIngestionResponse:
    try:
        adapter = JSONProductAdapter()
        products = adapter.fetch_products()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    summary = ingest_products(db, products, source=adapter.source_name)
    return _to_ingestion_response(summary, adapter.source_name)


@router.post("/ingestion/dummyjson", response_model=AdminIngestionResponse)
def admin_ingest_dummyjson(
    _: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
) -> AdminIngestionResponse:
    try:
        adapter = DummyJSONProductAdapter()
        products = adapter.fetch_products()
    except DummyJSONTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc
    except DummyJSONNetworkError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except DummyJSONInvalidResponseError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    summary = ingest_products(db, products, source=adapter.source_name)
    return _to_ingestion_response(summary, adapter.source_name)
