from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.ingestion import IngestionSummary
from app.services.ingestion.dummyjson_adapter import (
    DummyJSONInvalidResponseError,
    DummyJSONNetworkError,
    DummyJSONProductAdapter,
    DummyJSONTimeoutError,
)
from app.services.ingestion.ingestion_service import ingest_products
from app.services.ingestion.json_adapter import JSONProductAdapter
from app.services.ingestion.mock_adapter import MockProductAdapter

router = APIRouter(prefix="/api/v1/ingestion", tags=["ingestion"])


@router.post("/mock", response_model=IngestionSummary)
def ingest_mock_products(db: Session = Depends(get_db)) -> IngestionSummary:
    adapter = MockProductAdapter()
    products = adapter.fetch_products()
    return ingest_products(db, products, source=adapter.source_name)


@router.post("/local", response_model=IngestionSummary)
def ingest_local_products(db: Session = Depends(get_db)) -> IngestionSummary:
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

    return ingest_products(db, products, source=adapter.source_name)


@router.post("/dummyjson", response_model=IngestionSummary)
def ingest_dummyjson_products(db: Session = Depends(get_db)) -> IngestionSummary:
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

    return ingest_products(db, products, source=adapter.source_name)
