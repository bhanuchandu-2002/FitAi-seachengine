from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.search_history import SearchHistory
from app.models.user import User

MAX_HISTORY_ITEMS = 20


def record_search(
    db: Session,
    user: User,
    query: str,
    *,
    source: str = "catalog",
) -> SearchHistory:
    normalized = query.strip()
    if not normalized:
        raise ValueError("Query cannot be empty")

    existing = db.scalar(
        select(SearchHistory).where(
            SearchHistory.user_id == user.id,
            SearchHistory.query == normalized,
            SearchHistory.source == source,
        )
    )
    if existing is not None:
        db.delete(existing)
        db.flush()

    entry = SearchHistory(user_id=user.id, query=normalized, source=source)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    _trim_history(db, user)
    return entry


def _trim_history(db: Session, user: User) -> None:
    entries = list(
        db.scalars(
            select(SearchHistory)
            .where(SearchHistory.user_id == user.id)
            .order_by(SearchHistory.created_at.desc())
        ).all()
    )
    if len(entries) <= MAX_HISTORY_ITEMS:
        return

    for entry in entries[MAX_HISTORY_ITEMS:]:
        db.delete(entry)
    db.commit()


def get_recent_searches(
    db: Session,
    user: User,
    *,
    limit: int = 10,
) -> list[SearchHistory]:
    return list(
        db.scalars(
            select(SearchHistory)
            .where(SearchHistory.user_id == user.id)
            .order_by(SearchHistory.created_at.desc())
            .limit(limit)
        ).all()
    )


def clear_search_history(db: Session, user: User) -> None:
    db.execute(delete(SearchHistory).where(SearchHistory.user_id == user.id))
    db.commit()
