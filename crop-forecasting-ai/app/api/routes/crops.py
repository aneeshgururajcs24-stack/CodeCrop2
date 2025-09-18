from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import logging

from core.models.crop import (
    CropRecommendationRequest, CropRecommendationResponse,
    CropTypeResponse
)
from core.services.forecasting_service import forecasting_service

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/recommend", response_model=CropRecommendationResponse)
async def get_crop_recommendations(request: CropRecommendationRequest):
    """
    Get personalized crop recommendations based on location, constraints, and preferences
    
    - **location**: Farmer's location (state/county)
    - **farm_size_acres**: Farm size in acres
    - **soil_type**: Soil type (optional)
    - **water_availability**: Water availability level (low/medium/high)
    - **budget_range**: Budget range (optional)
    - **risk_tolerance**: Risk tolerance (low/medium/high)
    - **preferred_crops**: List of preferred crop types (optional)
    - **planning_horizon_months**: Planning period in months (1-24)
    
    Returns top crop recommendations with:
    - Confidence scores
    - Expected profit per acre
    - Risk assessments
    - Optimal timing
    - Market demand forecasts
    - Detailed reasoning
    """
    try:
        recommendations = await forecasting_service.get_crop_recommendations(request)
        return recommendations
        
    except Exception as e:
        logger.error(f"Error in crop recommendations endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/", response_model=List[CropTypeResponse])
async def list_crops(
    category: Optional[str] = Query(None, description="Filter by crop category"),
    growing_season: Optional[str] = Query(None, description="Filter by growing season"),
    water_requirements: Optional[str] = Query(None, description="Filter by water requirements")
):
    """
    Get list of all supported crops with their details
    
    - **category**: Filter by crop category (grains, vegetables, fruits, legumes)
    - **growing_season**: Filter by growing season (spring, summer, fall, winter)
    - **water_requirements**: Filter by water requirements (low, medium, high)
    """
    try:
        from ml.inference.model_manager import get_model_manager
        
        model_manager = await get_model_manager()
        available_crops = model_manager.get_available_crops()
        
        # Convert to response format with additional details
        crops = []
        for crop in available_crops:
            crop_details = CropTypeResponse(
                id=crop["id"],
                name=crop["name"],
                scientific_name=_get_scientific_name(crop["name"]),
                category=_get_crop_category(crop["name"]),
                growing_season=_get_growing_season(crop["name"]),
                typical_yield_per_acre=_get_typical_yield(crop["name"]),
                water_requirements=_get_water_requirements(crop["name"]),
                soil_type_preference=_get_soil_preference(crop["name"]),
                days_to_maturity=_get_days_to_maturity(crop["name"]),
                is_active=True,
                created_at=_get_default_datetime(),
                updated_at=_get_default_datetime()
            )
            
            # Apply filters
            if category and crop_details.category.lower() != category.lower():
                continue
            if growing_season and crop_details.growing_season.lower() != growing_season.lower():
                continue
            if water_requirements and crop_details.water_requirements.lower() != water_requirements.lower():
                continue
                
            crops.append(crop_details)
        
        return crops
        
    except Exception as e:
        logger.error(f"Error in list crops endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{crop_id}", response_model=CropTypeResponse)
async def get_crop_details(crop_id: int):
    """
    Get detailed information about a specific crop
    
    - **crop_id**: Unique identifier for the crop
    
    Returns comprehensive crop information including:
    - Scientific name
    - Category and classification
    - Growing requirements
    - Typical yields
    - Seasonality information
    """
    try:
        from ml.inference.model_manager import get_model_manager
        
        model_manager = await get_model_manager()
        available_crops = model_manager.get_available_crops()
        
        # Find the specific crop
        crop = next((c for c in available_crops if c["id"] == crop_id), None)
        
        if not crop:
            raise HTTPException(
                status_code=404,
                detail=f"Crop with ID {crop_id} not found"
            )
        
        crop_details = CropTypeResponse(
            id=crop["id"],
            name=crop["name"],
            scientific_name=_get_scientific_name(crop["name"]),
            category=_get_crop_category(crop["name"]),
            growing_season=_get_growing_season(crop["name"]),
            typical_yield_per_acre=_get_typical_yield(crop["name"]),
            water_requirements=_get_water_requirements(crop["name"]),
            soil_type_preference=_get_soil_preference(crop["name"]),
            days_to_maturity=_get_days_to_maturity(crop["name"]),
            is_active=True,
            created_at=_get_default_datetime(),
            updated_at=_get_default_datetime()
        )
        
        return crop_details
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in get crop details endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{crop_id}/suitability")
async def assess_crop_suitability(
    crop_id: int,
    location: str = Query(..., description="Geographic location"),
    soil_type: Optional[str] = Query(None, description="Soil type"),
    water_availability: str = Query(..., description="Water availability level"),
    farm_size_acres: float = Query(..., gt=0, description="Farm size in acres")
):
    """
    Assess suitability of a specific crop for given conditions
    
    - **crop_id**: Crop to assess
    - **location**: Geographic location
    - **soil_type**: Soil type (optional)
    - **water_availability**: Water availability level
    - **farm_size_acres**: Farm size in acres
    
    Returns suitability assessment including:
    - Suitability score (0-1)
    - Risk factors
    - Recommendations
    - Expected performance
    """
    try:
        from ml.inference.model_manager import get_model_manager
        
        model_manager = await get_model_manager()
        
        # Get crop insights
        insights = await model_manager.get_crop_insights(crop_id)
        
        if not insights:
            raise HTTPException(
                status_code=404,
                detail=f"Crop {crop_id} not found or no data available"
            )
        
        # Calculate suitability score based on various factors
        suitability_score = _calculate_suitability_score(
            crop_id, location, soil_type, water_availability, farm_size_acres, insights
        )
        
        # Generate risk factors and recommendations
        risk_factors = _assess_risk_factors(crop_id, location, water_availability, insights)
        recommendations = _generate_suitability_recommendations(
            crop_id, suitability_score, risk_factors, insights
        )
        
        return {
            "crop_id": crop_id,
            "crop_name": insights["crop_name"],
            "location": location,
            "suitability_score": suitability_score,
            "suitability_level": _get_suitability_level(suitability_score),
            "risk_factors": risk_factors,
            "recommendations": recommendations,
            "expected_yield_per_acre": _estimate_yield_for_conditions(crop_id, suitability_score),
            "water_requirement_match": _assess_water_match(crop_id, water_availability),
            "soil_suitability": _assess_soil_suitability(crop_id, soil_type),
            "economic_outlook": insights["market_outlook"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in crop suitability endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{crop_id}/optimal-timing")
async def get_optimal_timing(
    crop_id: int,
    location: str = Query(..., description="Geographic location"),
    planning_year: Optional[int] = Query(None, description="Year for planning (defaults to current year)")
):
    """
    Get optimal planting and harvesting timing for a crop in a specific location
    
    - **crop_id**: Crop to analyze
    - **location**: Geographic location
    - **planning_year**: Year for planning (optional)
    
    Returns optimal timing recommendations including:
    - Planting windows
    - Harvesting periods
    - Market timing considerations
    - Weather-based adjustments
    """
    try:
        from ml.inference.model_manager import get_model_manager
        
        model_manager = await get_model_manager()
        insights = await model_manager.get_crop_insights(crop_id)
        
        if not insights:
            raise HTTPException(
                status_code=404,
                detail=f"Crop {crop_id} not found"
            )
        
        # Generate timing recommendations
        timing_data = _generate_timing_recommendations(crop_id, location, planning_year, insights)
        
        return timing_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in optimal timing endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/categories")
async def get_crop_categories():
    """
    Get list of available crop categories
    """
    return {
        "categories": [
            {
                "name": "grains",
                "description": "Cereal grains and staple crops",
                "examples": ["corn", "wheat", "rice", "barley"]
            },
            {
                "name": "vegetables",
                "description": "Fresh vegetable crops",
                "examples": ["tomato", "potato", "carrot", "lettuce"]
            },
            {
                "name": "fruits",
                "description": "Fruit crops and orchards",
                "examples": ["apple", "citrus", "berries"]
            },
            {
                "name": "legumes",
                "description": "Nitrogen-fixing legume crops",
                "examples": ["soybean", "peas", "beans", "lentils"]
            }
        ]
    }

# Helper functions for crop data
def _get_scientific_name(crop_name: str) -> str:
    """Get scientific name for crop"""
    scientific_names = {
        "corn": "Zea mays",
        "wheat": "Triticum aestivum",
        "soybean": "Glycine max",
        "tomato": "Solanum lycopersicum",
        "potato": "Solanum tuberosum"
    }
    return scientific_names.get(crop_name.lower(), f"{crop_name} species")

def _get_crop_category(crop_name: str) -> str:
    """Get category for crop"""
    categories = {
        "corn": "grains",
        "wheat": "grains",
        "soybean": "legumes",
        "tomato": "vegetables",
        "potato": "vegetables"
    }
    return categories.get(crop_name.lower(), "other")

def _get_growing_season(crop_name: str) -> str:
    """Get primary growing season"""
    seasons = {
        "corn": "summer",
        "wheat": "spring",
        "soybean": "summer",
        "tomato": "summer",
        "potato": "spring"
    }
    return seasons.get(crop_name.lower(), "spring")

def _get_typical_yield(crop_name: str) -> float:
    """Get typical yield per acre"""
    yields = {
        "corn": 180.0,
        "wheat": 45.0,
        "soybean": 50.0,
        "tomato": 25.0,
        "potato": 400.0
    }
    return yields.get(crop_name.lower(), 100.0)

def _get_water_requirements(crop_name: str) -> str:
    """Get water requirements"""
    water_reqs = {
        "corn": "high",
        "wheat": "medium",
        "soybean": "medium",
        "tomato": "high",
        "potato": "medium"
    }
    return water_reqs.get(crop_name.lower(), "medium")

def _get_soil_preference(crop_name: str) -> str:
    """Get soil preference"""
    soil_prefs = {
        "corn": "fertile loam",
        "wheat": "well-drained loam",
        "soybean": "well-drained loam",
        "tomato": "well-drained sandy loam",
        "potato": "loose, well-drained soil"
    }
    return soil_prefs.get(crop_name.lower(), "well-drained soil")

def _get_days_to_maturity(crop_name: str) -> int:
    """Get days to maturity"""
    maturity_days = {
        "corn": 100,
        "wheat": 120,
        "soybean": 115,
        "tomato": 80,
        "potato": 90
    }
    return maturity_days.get(crop_name.lower(), 100)

def _get_default_datetime():
    """Get default datetime for created/updated fields"""
    from datetime import datetime
    return datetime.now()

def _calculate_suitability_score(
    crop_id: int, location: str, soil_type: str, water_availability: str, 
    farm_size_acres: float, insights: dict
) -> float:
    """Calculate crop suitability score"""
    score = 0.5  # Base score
    
    # Water availability match
    crop_name = insights["crop_name"].lower()
    required_water = _get_water_requirements(crop_name)
    
    if water_availability == required_water:
        score += 0.2
    elif (water_availability == "high" and required_water == "medium") or \
         (water_availability == "medium" and required_water == "low"):
        score += 0.1
    
    # Market conditions
    if insights["expected_price_change_pct"] > 0:
        score += 0.15
    
    # Risk factor
    risk_score = insights["risk_score"]
    score += 0.15 * (1 - risk_score)
    
    return min(max(score, 0.0), 1.0)

def _assess_risk_factors(crop_id: int, location: str, water_availability: str, insights: dict) -> List[str]:
    """Assess risk factors for crop"""
    risks = []
    
    if insights["volatility_index"] > 20:
        risks.append("High price volatility expected")
    
    if insights["risk_score"] > 0.6:
        risks.append("High market risk profile")
    
    if water_availability == "low":
        risks.append("Water scarcity may affect yield")
    
    return risks

def _generate_suitability_recommendations(
    crop_id: int, suitability_score: float, risk_factors: List[str], insights: dict
) -> List[str]:
    """Generate suitability recommendations"""
    recommendations = []
    
    if suitability_score > 0.7:
        recommendations.append("Highly suitable crop for your conditions")
    elif suitability_score > 0.5:
        recommendations.append("Moderately suitable with proper management")
    else:
        recommendations.append("Consider alternative crops or improved conditions")
    
    if risk_factors:
        recommendations.append("Implement risk mitigation strategies")
    
    recommendations.append("Monitor market conditions regularly")
    
    return recommendations

def _get_suitability_level(score: float) -> str:
    """Convert score to suitability level"""
    if score > 0.7:
        return "High"
    elif score > 0.5:
        return "Medium"
    else:
        return "Low"

def _estimate_yield_for_conditions(crop_id: int, suitability_score: float) -> float:
    """Estimate yield based on suitability"""
    # This would be more sophisticated in real implementation
    base_yield = 100.0  # Default
    return base_yield * suitability_score

def _assess_water_match(crop_id: int, water_availability: str) -> str:
    """Assess water requirement match"""
    # Simplified assessment
    return "Good match" if water_availability in ["medium", "high"] else "Challenging"

def _assess_soil_suitability(crop_id: int, soil_type: str) -> str:
    """Assess soil suitability"""
    return "Suitable" if soil_type else "Assessment needed"

def _generate_timing_recommendations(
    crop_id: int, location: str, planning_year: int, insights: dict
) -> dict:
    """Generate timing recommendations"""
    from datetime import datetime, timedelta
    
    # Simplified timing logic
    optimal_timing = insights.get("optimal_timing", {})
    
    return {
        "crop_id": crop_id,
        "crop_name": insights["crop_name"],
        "location": location,
        "planting_window": {
            "optimal_date": optimal_timing.get("optimal_planting_date"),
            "earliest_date": (datetime.now() + timedelta(days=30)).isoformat(),
            "latest_date": (datetime.now() + timedelta(days=90)).isoformat()
        },
        "harvesting_window": {
            "optimal_date": optimal_timing.get("optimal_selling_date"),
            "earliest_date": (datetime.now() + timedelta(days=120)).isoformat(),
            "latest_date": (datetime.now() + timedelta(days=150)).isoformat()
        },
        "market_timing": "Align with peak demand periods",
        "weather_considerations": "Monitor frost dates and rainfall patterns"
    }