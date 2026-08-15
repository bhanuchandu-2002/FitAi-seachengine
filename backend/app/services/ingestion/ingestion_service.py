from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import Product
from app.schemas.ingestion import IngestionSummary, NormalizedProduct
from app.services.ingestion.normalizer import normalize_product


def _find_existing_product(
    db: Session,
    source: str,
    source_product_id: str,
) -> Product | None:
    return db.scalar(
        select(Product).where(
            Product.source == source,
            Product.source_product_id == source_product_id,
        )
    )


def ingest_products(
    db: Session,
    products: list[NormalizedProduct],
    *,
    source: str,
) -> IngestionSummary:
    created = 0
    updated = 0

    for raw_product in products:
        normalized = normalize_product(raw_product)
        product_data = normalized.model_dump(mode="json")

        existing_product = None
        if normalized.source_product_id is not None:
            existing_product = _find_existing_product(
                db,
                normalized.source,
                normalized.source_product_id,
            )

        if existing_product is not None:
            previous_price = float(existing_product.price)
            new_price = float(normalized.price)
            if previous_price != new_price:
                from app.services.price_history_service import record_price_snapshot

                record_price_snapshot(
                    db,
                    product_id=existing_product.id,
                    store="FitAI Catalog",
                    offer_key=str(existing_product.id),
                    price=new_price,
                    currency=normalized.currency,
                )
            for field, value in product_data.items():
                setattr(existing_product, field, value)
            updated += 1
        else:
            product = Product(**product_data)
            db.add(product)
            db.flush()
            from app.services.price_history_service import record_price_snapshot

            record_price_snapshot(
                db,
                product_id=product.id,
                store="FitAI Catalog",
                offer_key=str(product.id),
                price=float(product.price),
                currency=product.currency,
            )
            created += 1

    db.commit()

    return IngestionSummary(
        source=source,
        received=len(products),
        created=created,
        updated=updated,
    )
