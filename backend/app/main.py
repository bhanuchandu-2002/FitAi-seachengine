from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.admin import router as admin_router
from app.api.affiliate import router as affiliate_router
from app.api.auth import router as auth_router
from app.api.body_scan import router as body_scan_router
from app.api.brand_sizes import admin_router as brand_sizes_admin_router
from app.api.brand_sizes import router as brand_sizes_router
from app.api.commerce import router as commerce_router
from app.api.ingestion import router as ingestion_router
from app.api.interactions import router as interactions_router
from app.api.marketplace import router as marketplace_router
from app.api.outfit_recommendation import router as outfit_recommendation_router
from app.api.product_search import router as product_search_router
from app.api.products import router as products_router
from app.api.profile import router as profile_router
from app.api.recommendations import router as recommendations_router
from app.api.search_history import router as search_history_router
from app.api.size_recommendation import router as size_recommendation_router
from app.api.user_outfit import router as user_outfit_router
from app.api.wishlist import router as wishlist_router
from app.core.config import settings
from app.database.session import engine

_UPLOADS_DIR = Path(__file__).resolve().parents[1] / "uploads"
_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered fashion recommendation platform",
    version=settings.APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in settings.ALLOWED_ORIGINS.split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(body_scan_router)
app.include_router(products_router)
app.include_router(product_search_router)
app.include_router(outfit_recommendation_router)
app.include_router(ingestion_router)
app.include_router(recommendations_router)
app.include_router(interactions_router)
app.include_router(wishlist_router)
app.include_router(user_outfit_router)
app.include_router(search_history_router)
app.include_router(size_recommendation_router)
app.include_router(brand_sizes_router)
app.include_router(brand_sizes_admin_router)
app.include_router(admin_router)
app.include_router(affiliate_router)
app.include_router(commerce_router)
app.include_router(marketplace_router)

app.mount("/uploads", StaticFiles(directory=str(_UPLOADS_DIR)), name="uploads")


@app.get("/")
def root():
    return {
        "message": "Welcome to FitAI API"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
    }


@app.get("/health/ready")
def readiness():
    database_status = "connected"
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        database_status = "disconnected"

    return {
        "status": "ready" if database_status == "connected" else "degraded",
        "service": settings.APP_NAME,
        "database": database_status,
    }
