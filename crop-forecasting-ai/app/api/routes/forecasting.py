from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
import logging

from core.models.forecast import (
    ForecastRequest, ForecastResultResponse, BatchForecastResponse,
    SingleCropForecastRequest, ForecastType, ModelType
)
from core.services.forecasting_service import forecasting_service

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/demand", response_model=ForecastResultResponse)
async def forecast_crop_demand(
    crop_id: int,
    region: str,
    periods: int = Query(default=30, ge=1, le=365, description="Forecast horizon in days"),
    confidence_level: float = Query(default=0.95, ge=0.8, le=0.99, description="Confidence level")
):
    """
    Generate demand forecast for a specific crop
    
    - **crop_id**: ID of the crop to forecast
    - **region**: Geographic region for forecast
    - **periods**: Number of days to forecast (1-365)
    - **confidence_level**: Statistical confidence level (0.8-0.99)
    """
    try:
        forecast = await forecasting_service.generate_single_forecast(
            crop_id=crop_id,
            region=region,
            forecast_type=ForecastType.DEMAND,
            forecast_horizon_days=periods,
            confidence_level=confidence_level
        )
        
        if not forecast:
            raise HTTPException(
                status_code=404,
                detail=f"Unable to generate forecast for crop {crop_id}. Model may not be available."
            )
        
        return forecast
        
    except Exception as e:
        logger.error(f"Error in demand forecast endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/price", response_model=ForecastResultResponse)
async def forecast_crop_price(
    crop_id: int,
    region: str,
    periods: int = Query(default=30, ge=1, le=365),
    confidence_level: float = Query(default=0.95, ge=0.8, le=0.99)
):
    """
    Generate price forecast for a specific crop
    
    Similar to demand forecast but focuses on price predictions
    """
    try:
        forecast = await forecasting_service.generate_single_forecast(
            crop_id=crop_id,
            region=region,
            forecast_type=ForecastType.PRICE,
            forecast_horizon_days=periods,
            confidence_level=confidence_level
        )
        
        if not forecast:
            raise HTTPException(
                status_code=404,
                detail=f"Unable to generate price forecast for crop {crop_id}"
            )
        
        return forecast
        
    except Exception as e:
        logger.error(f"Error in price forecast endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/batch", response_model=BatchForecastResponse)
async def batch_forecast(request: ForecastRequest):
    """
    Generate forecasts for multiple crops at once
    
    - **crop_ids**: List of crop IDs to forecast
    - **region**: Geographic region
    - **forecast_type**: Type of forecast (demand, price, yield)
    - **forecast_horizon_days**: Forecast period in days
    - **model_type**: Specific model to use (optional)
    - **confidence_level**: Statistical confidence level
    """
    try:
        if len(request.crop_ids) > 10:
            raise HTTPException(
                status_code=400,
                detail="Maximum 10 crops allowed per batch request"
            )
        
        batch_forecast = await forecasting_service.generate_batch_forecast(request)
        return batch_forecast
        
    except Exception as e:
        logger.error(f"Error in batch forecast endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/trends/{crop_id}")
async def get_crop_trends(
    crop_id: int,
    region: str = Query(..., description="Geographic region"),
    analysis_period_days: int = Query(default=90, ge=30, le=365, description="Analysis period")
):
    """
    Get trend analysis for a specific crop
    
    - **crop_id**: Crop ID to analyze
    - **region**: Geographic region
    - **analysis_period_days**: Period for trend analysis
    """
    try:
        trends = await forecasting_service.analyze_trends(crop_id, region)
        
        if not trends:
            raise HTTPException(
                status_code=404,
                detail=f"Unable to analyze trends for crop {crop_id}"
            )
        
        return trends
        
    except Exception as e:
        logger.error(f"Error in trends endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/insights/{crop_id}")
async def get_crop_insights(crop_id: int):
    """
    Get comprehensive insights and analytics for a specific crop
    
    - **crop_id**: Crop ID to analyze
    
    Returns detailed insights including:
    - Price trend analysis
    - Volatility assessment
    - Risk scoring
    - Market recommendations
    - Optimal timing suggestions
    """
    try:
        from ml.inference.model_manager import get_model_manager
        
        model_manager = await get_model_manager()
        insights = await model_manager.get_crop_insights(crop_id)
        
        if not insights:
            raise HTTPException(
                status_code=404,
                detail=f"No insights available for crop {crop_id}. Model may not be trained."
            )
        
        return insights
        
    except Exception as e:
        logger.error(f"Error in insights endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/models/status")
async def get_model_status():
    """
    Get status information about available forecasting models
    
    Returns information about:
    - Available crop models
    - Model training status
    - Last update times
    - Data availability
    """
    try:
        from ml.inference.model_manager import get_model_manager
        
        model_manager = await get_model_manager()
        available_crops = model_manager.get_available_crops()
        
        status = {
            "total_models": len(available_crops),
            "available_crops": available_crops,
            "model_types": ["prophet", "ensemble"],
            "status": "operational",
            "last_updated": "2024-01-01T00:00:00"  # Would be dynamic in real implementation
        }
        
        return status
        
    except Exception as e:
        logger.error(f"Error in model status endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/single", response_model=ForecastResultResponse)
async def single_crop_forecast(request: SingleCropForecastRequest):
    """
    Generate forecast for a single crop with detailed parameters
    
    More flexible endpoint for single crop forecasting with full parameter control
    """
    try:
        forecast = await forecasting_service.generate_single_forecast(
            crop_id=request.crop_id,
            region=request.region,
            forecast_type=request.forecast_type,
            forecast_horizon_days=request.forecast_horizon_days,
            confidence_level=request.confidence_level
        )
        
        if not forecast:
            raise HTTPException(
                status_code=404,
                detail=f"Unable to generate forecast for crop {request.crop_id}"
            )
        
        return forecast
        
    except Exception as e:
        logger.error(f"Error in single forecast endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/available-crops")
async def get_available_crops():
    """
    Get list of crops available for forecasting
    
    Returns list of crops with their IDs, names, and model status
    """
    try:
        from ml.inference.model_manager import get_model_manager
        
        model_manager = await get_model_manager()
        crops = model_manager.get_available_crops()
        
        return {
            "crops": crops,
            "total_count": len(crops),
            "supported_forecast_types": ["demand", "price", "yield", "combined"]
        }
        
    except Exception as e:
        logger.error(f"Error in available crops endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/forecast-types")
async def get_forecast_types():
    """
    Get available forecast types and their descriptions
    """
    return {
        "forecast_types": [
            {
                "type": "demand",
                "description": "Market demand forecasting",
                "use_case": "Predict market demand levels for crop planning"
            },
            {
                "type": "price",
                "description": "Price forecasting",
                "use_case": "Predict crop prices for profit optimization"
            },
            {
                "type": "yield",
                "description": "Yield forecasting",
                "use_case": "Predict crop yield for production planning"
            },
            {
                "type": "combined",
                "description": "Combined multi-factor forecasting",
                "use_case": "Comprehensive forecasting including multiple factors"
            }
        ]
    }