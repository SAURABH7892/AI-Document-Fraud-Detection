
"""FastAPI Application entrypoint for DocShield AI."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from backend.app.core.config import settings
from backend.app.db.session import engine, SessionLocal
from backend.app.db.init_db import init_db
from backend.app.api.v1.endpoints import (
    auth,
    documents,
    verifications,
    dashboard,
)


# --------------------------------------------------
# Logging Configuration
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger("docshield")


# --------------------------------------------------
# Application Lifespan
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database and application services."""

    logger.info("Initializing DocShield AI database and services...")

    db = SessionLocal()

    try:
        init_db(db)
        logger.info("Database initialization completed.")

    except Exception:
        logger.exception("Database initialization failed.")
        raise

    finally:
        db.close()

    logger.info("Startup complete. DocShield AI backend ready.")

    yield

    logger.info("DocShield AI backend shutting down.")


# --------------------------------------------------
# FastAPI Application
# --------------------------------------------------

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "DocShield AI — AI-Based Document Fraud Detection "
        "and Verification System API"
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


# --------------------------------------------------
# CORS Configuration
# --------------------------------------------------

VERCEL_FRONTEND_URL = (
    "https://ai-document-fraud-detection-m4otmeenc-doc-shield2.vercel.app"
)

ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in settings.CORS_ORIGINS
    if origin.strip()
]

# Add production Vercel frontend
if VERCEL_FRONTEND_URL not in ALLOWED_ORIGINS:
    ALLOWED_ORIGINS.append(VERCEL_FRONTEND_URL)

# Remove duplicate origins
ALLOWED_ORIGINS = list(set(ALLOWED_ORIGINS))

logger.info("Configured CORS origins: %s", ALLOWED_ORIGINS)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# API Routers
# --------------------------------------------------

app.include_router(
    auth.router,
    prefix=f"{settings.API_V1_STR}/auth",
    tags=["Authentication"],
)

app.include_router(
    documents.router,
    prefix=f"{settings.API_V1_STR}/documents",
    tags=["Documents"],
)

app.include_router(
    verifications.router,
    prefix=f"{settings.API_V1_STR}/verifications",
    tags=["Verifications"],
)

app.include_router(
    dashboard.router,
    prefix=f"{settings.API_V1_STR}/dashboard",
    tags=["Dashboard"],
)


# --------------------------------------------------
# Health Check Endpoint
# --------------------------------------------------

@app.get("/health", tags=["Operational"])
def health_check():
    """Check whether the application is running."""

    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "environment": settings.APP_ENV,
    }


# --------------------------------------------------
# Readiness Check Endpoint
# --------------------------------------------------

@app.get("/ready", tags=["Operational"])
def readiness_check():
    """Check database connectivity and service readiness."""

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        return {
            "status": "ready",
            "database": "connected",
            "storage": settings.STORAGE_TYPE,
            "worker_mode": settings.WORKER_MODE,
        }

    except Exception:
        logger.exception("Database readiness probe failed.")

        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "not_ready",
                "database": "disconnected",
            },
        )


# --------------------------------------------------
# Root Endpoint
# --------------------------------------------------

@app.get("/", tags=["Operational"])
def root_endpoint():
    """Return API information."""

    return {
        "message": (
            "Welcome to DocShield AI — AI-Based Document "
            "Fraud Detection and Verification System API"
        ),
        "docs": "/docs",
        "version": "1.0.0",
    }
