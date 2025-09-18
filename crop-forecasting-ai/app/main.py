from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import time
import logging
from contextlib import asynccontextmanager

from app.config import settings
from app.api.routes import forecasting, crops, analytics
from data.storage.database import init_db

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT,
    filename=settings.LOG_FILE if settings.LOG_FILE else None
)

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting Crop Forecasting AI application...")
    
    # Initialize database
    try:
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise
    
    # Load ML models (if needed)
    try:
        # Import and initialize model manager
        from ml.inference.model_manager import ModelManager
        model_manager = ModelManager()
        await model_manager.load_models()
        app.state.model_manager = model_manager
        logger.info("ML models loaded successfully")
    except Exception as e:
        logger.warning(f"Failed to load ML models: {e}")
        app.state.model_manager = None
    
    yield
    
    # Shutdown
    logger.info("Shutting down Crop Forecasting AI application...")

# Create FastAPI application
app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.DESCRIPTION,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if settings.ENV == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"]  # Configure properly in production
    )

# Add request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

# Exception handlers
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc), "type": "value_error"}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "type": "internal_error"}
    )

# Include routers
app.include_router(
    forecasting.router,
    prefix=f"{settings.API_V1_STR}/forecast",
    tags=["forecasting"]
)

app.include_router(
    crops.router,
    prefix=f"{settings.API_V1_STR}/crops",
    tags=["crops"]
)

app.include_router(
    analytics.router,
    prefix=f"{settings.API_V1_STR}/analytics",
    tags=["analytics"]
)

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Welcome to Crop Forecasting AI",
        "version": settings.VERSION,
        "environment": settings.ENV,
        "docs_url": f"{settings.API_V1_STR}/docs",
        "status": "healthy"
    }

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check database connectivity
        from data.storage.database import get_database_health
        db_healthy = await get_database_health()
        
        # Check model availability
        model_healthy = hasattr(app.state, 'model_manager') and app.state.model_manager is not None
        
        return {
            "status": "healthy" if db_healthy and model_healthy else "degraded",
            "database": "healthy" if db_healthy else "unhealthy",
            "models": "loaded" if model_healthy else "not_loaded",
            "timestamp": time.time()
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": time.time()
            }
        )

# Metrics endpoint (if monitoring enabled)
if settings.ENABLE_METRICS:
    @app.get("/metrics")
    async def metrics():
        """Prometheus metrics endpoint"""
        # Implement metrics collection here
        return {"message": "Metrics endpoint - implement with prometheus_client"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.RELOAD,
        log_level=settings.LOG_LEVEL.lower()
    )