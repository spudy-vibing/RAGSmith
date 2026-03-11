"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import documents, health, strategies, tests
from app.api.websocket import handle_websocket
from app.config import get_settings
from app.database import lifespan_connections

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    async with lifespan_connections():
        yield
    # Shutdown handled by context manager


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="RAG Strategy Testing & Visualization Platform for SEC Filings",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, tags=["Health"])
app.include_router(documents.router, prefix=settings.api_prefix, tags=["Documents"])
app.include_router(strategies.router, prefix=settings.api_prefix, tags=["Strategies"])
app.include_router(tests.router, prefix=settings.api_prefix, tags=["Tests"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
    }


@app.websocket("/ws/tests")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time test progress updates."""
    await handle_websocket(websocket)
