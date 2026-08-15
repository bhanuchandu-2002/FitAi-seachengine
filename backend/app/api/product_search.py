from fastapi import APIRouter, HTTPException, Query, status

from app.core.config import settings
from app.services.product_search.factory import get_product_search_provider
from app.services.product_search.providers.serpapi import (
    ProductSearchConfigurationError,
    ProductSearchInvalidResponseError,
    ProductSearchNetworkError,
    ProductSearchTimeoutError,
)
from app.services.product_search.schemas import (
    MAX_SEARCH_QUERY_LENGTH,
    ProductSearchResponse,
)

router = APIRouter(prefix="/api/v1/product-search", tags=["product-search"])


@router.get("", response_model=ProductSearchResponse)
def search_products(
    query: str = Query(..., min_length=1, max_length=MAX_SEARCH_QUERY_LENGTH),
    limit: int = Query(20, ge=1),
) -> ProductSearchResponse:
    normalized_query = query.strip()
    if not normalized_query:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="query cannot be empty",
        )

    if limit > settings.PRODUCT_SEARCH_MAX_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"limit cannot exceed {settings.PRODUCT_SEARCH_MAX_LIMIT}",
        )

    provider = get_product_search_provider()

    try:
        items = provider.search_products(normalized_query, limit=limit)
    except ProductSearchTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc
    except ProductSearchConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except (ProductSearchNetworkError, ProductSearchInvalidResponseError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return ProductSearchResponse(
        query=normalized_query,
        provider=provider.provider_name,
        items=items,
        count=len(items),
    )
