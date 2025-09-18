from fastapi import Depends, HTTPException, status
from typing import AsyncGenerator
import logging

from data.storage.database import get_async_session, AsyncSession
from ml.inference.model_manager import get_model_manager, ModelManager

logger = logging.getLogger(__name__)

# Database dependency
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database session"""
    async with get_async_session() as session:
        yield session

# Model manager dependency  
async def get_models() -> ModelManager:
    """FastAPI dependency for model manager"""
    try:
        return await get_model_manager()
    except Exception as e:
        logger.error(f"Failed to get model manager: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ML models temporarily unavailable"
        )

# Health check dependency
async def check_service_health():
    """Check if core services are healthy"""
    try:
        # Check database
        from data.storage.database import get_database_health
        db_healthy = await get_database_health()
        
        # Check models
        model_manager = await get_model_manager()
        models_healthy = model_manager.is_initialized
        
        if not db_healthy or not models_healthy:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Core services not available"
            )
        
        return True
        
    except Exception as e:
        logger.error(f"Service health check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service health check failed"
        )