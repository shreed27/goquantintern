"""
Collateral Vault Management System - FastAPI Application
Main entry point for the backend service
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio

from app.database.schema import init_db
from app.api.vault import router as vault_router
from app.services.vault_monitor import VaultMonitor


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    await init_db()
    
    # Start background monitor
    monitor = VaultMonitor()
    monitor_task = asyncio.create_task(monitor.start_monitoring())
    
    yield
    
    # Shutdown
    monitor_task.cancel()
    try:
        await monitor_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Collateral Vault Management System",
    description="Non-custodial collateral vault management for perpetual futures DEX",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(vault_router, prefix="/api/v1", tags=["vault"])


@app.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "healthy", "service": "collateral-vault-manager"}


@app.get("/health")
async def health():
    """Detailed health check"""
    return {
        "status": "healthy",
        "service": "collateral-vault-manager",
        "version": "1.0.0",
    }

