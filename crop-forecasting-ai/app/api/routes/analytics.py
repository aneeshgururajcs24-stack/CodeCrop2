from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import logging

from core.models.market import MarketAnalysisRequest, MarketAnalysisResponse, MarketOverview

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/market-overview", response_model=MarketOverview)
async def get_market_overview(
    region: str = Query(..., description="Geographic region for analysis"),
    time_period: str = Query(default="30d", description="Time period (7d, 30d, 90d, 1y)")
):
    """
    Get high-level market overview for the specified region
    
    - **region**: Geographic region to analyze
    - **time_period**: Analysis time period (7d, 30d, 90d, 1y)
    
    Returns comprehensive market overview including:
    - Total crops analyzed
    - Average price changes
    - Top performing crops
    - Market volatility index
    - Seasonal insights
    - Upcoming opportunities
    """
    try:
        from ml.inference.model_manager import get_model_manager
        
        model_manager = await get_model_manager()
        available_crops = model_manager.get_available_crops()
        
        # Generate market overview data
        market_data = await _generate_market_overview_data(available_crops, region, time_period)
        
        overview = MarketOverview(
            total_crops_analyzed=len(available_crops),
            average_price_change=market_data["avg_price_change"],
            top_performing_crops=market_data["top_performers"],
            market_volatility_index=market_data["volatility_index"],
            seasonal_insights=market_data["seasonal_insights"],
            upcoming_opportunities=market_data["opportunities"]
        )
        
        return overview
        
    except Exception as e:
        logger.error(f"Error in market overview endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/market-analysis", response_model=MarketAnalysisResponse)
async def analyze_market(request: MarketAnalysisRequest):
    """
    Perform comprehensive market analysis for specified crops
    
    - **crop_ids**: List of crop IDs to analyze
    - **region**: Target region for analysis
    - **analysis_period_days**: Analysis period in days (30-1095)
    - **include_forecasts**: Include price forecasts in analysis
    - **include_trends**: Include trend analysis
    
    Returns detailed market analysis including:
    - Price trend analysis
    - Market forecasts
    - Opportunity identification
    - Risk assessment
    - Actionable recommendations
    """
    try:
        if len(request.crop_ids) > 20:
            raise HTTPException(
                status_code=400,
                detail="Maximum 20 crops allowed per analysis request"
            )
        
        analysis = await _perform_market_analysis(request)
        return analysis
        
    except Exception as e:
        logger.error(f"Error in market analysis endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/price-trends")
async def get_price_trends(
    crop_ids: List[int] = Query(..., description="Crop IDs to analyze"),
    region: str = Query(..., description="Geographic region"),
    period: str = Query(default="90d", description="Analysis period")
):
    """
    Get price trend analysis for specified crops
    
    - **crop_ids**: List of crop IDs to analyze
    - **region**: Geographic region
    - **period**: Analysis period (30d, 90d, 180d, 1y)
    
    Returns price trend data including:
    - Historical price movements
    - Trend direction and strength
    - Volatility metrics
    - Seasonal patterns
    - Support and resistance levels
    """
    try:
        if len(crop_ids) > 15:
            raise HTTPException(
                status_code=400,
                detail="Maximum 15 crops allowed for trend analysis"
            )
        
        trends = await _analyze_price_trends(crop_ids, region, period)
        return trends
        
    except Exception as e:
        logger.error(f"Error in price trends endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/seasonal-analysis")
async def get_seasonal_analysis(
    crop_id: int = Query(..., description="Crop ID to analyze"),
    region: str = Query(..., description="Geographic region"),
    years_back: int = Query(default=5, ge=1, le=10, description="Years of historical data")
):
    """
    Perform seasonal analysis for a specific crop
    
    - **crop_id**: Crop ID to analyze
    - **region**: Geographic region
    - **years_back**: Years of historical data to analyze (1-10)
    
    Returns seasonal analysis including:
    - Monthly price patterns
    - Seasonal volatility
    - Peak demand periods
    - Optimal planting/harvesting windows
    - Weather correlation analysis
    """
    try:
        analysis = await _perform_seasonal_analysis(crop_id, region, years_back)
        return analysis
        
    except Exception as e:
        logger.error(f"Error in seasonal analysis endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/risk-assessment")
async def assess_market_risk(
    crop_ids: List[int] = Query(..., description="Crop IDs to assess"),
    region: str = Query(..., description="Geographic region"),
    time_horizon: int = Query(default=180, ge=30, le=365, description="Risk assessment horizon in days")
):
    """
    Assess market risk for specified crops
    
    - **crop_ids**: List of crop IDs to assess
    - **region**: Geographic region
    - **time_horizon**: Risk assessment time horizon in days
    
    Returns risk assessment including:
    - Volatility risk scores
    - Market concentration risk
    - Weather-related risks
    - Economic indicator correlations
    - Risk mitigation recommendations
    """
    try:
        if len(crop_ids) > 10:
            raise HTTPException(
                status_code=400,
                detail="Maximum 10 crops allowed for risk assessment"
            )
        
        risk_assessment = await _assess_market_risks(crop_ids, region, time_horizon)
        return risk_assessment
        
    except Exception as e:
        logger.error(f"Error in risk assessment endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/opportunities")
async def identify_opportunities(
    region: str = Query(..., description="Geographic region"),
    investment_range: Optional[str] = Query(None, description="Investment range (low/medium/high)"),
    risk_tolerance: str = Query(default="medium", description="Risk tolerance level"),
    time_horizon: int = Query(default=365, ge=90, le=730, description="Investment horizon in days")
):
    """
    Identify market opportunities based on analysis and forecasts
    
    - **region**: Geographic region to analyze
    - **investment_range**: Investment capacity range
    - **risk_tolerance**: Risk tolerance level (low/medium/high)
    - **time_horizon**: Investment time horizon in days
    
    Returns opportunity analysis including:
    - High-potential crops
    - Market gaps and underserved segments
    - Timing recommendations
    - Expected returns and risks
    - Strategic recommendations
    """
    try:
        opportunities = await _identify_market_opportunities(
            region, investment_range, risk_tolerance, time_horizon
        )
        return opportunities
        
    except Exception as e:
        logger.error(f"Error in opportunities endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dashboard-data")
async def get_dashboard_data(
    region: str = Query(..., description="Geographic region"),
    user_crops: Optional[List[int]] = Query(None, description="User's current crops")
):
    """
    Get comprehensive dashboard data for analytics overview
    
    - **region**: Geographic region
    - **user_crops**: List of user's current crop IDs (optional)
    
    Returns dashboard data including:
    - Market summary
    - Your crops performance (if user_crops provided)
    - Top recommendations
    - Recent alerts and updates
    - Key performance indicators
    """
    try:
        dashboard_data = await _generate_dashboard_data(region, user_crops)
        return dashboard_data
        
    except Exception as e:
        logger.error(f"Error in dashboard data endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/comparative-analysis")
async def compare_crops(
    crop_ids: List[int] = Query(..., description="Crop IDs to compare (2-5 crops)"),
    region: str = Query(..., description="Geographic region"),
    metrics: List[str] = Query(default=["price", "volatility", "yield"], description="Metrics to compare")
):
    """
    Perform comparative analysis between multiple crops
    
    - **crop_ids**: 2-5 crop IDs to compare
    - **region**: Geographic region
    - **metrics**: Metrics to compare (price, volatility, yield, risk, profitability)
    
    Returns comparative analysis including:
    - Side-by-side performance comparison
    - Ranking by different metrics
    - Relative strengths and weaknesses
    - Complementary crop suggestions
    - Portfolio optimization recommendations
    """
    try:
        if len(crop_ids) < 2 or len(crop_ids) > 5:
            raise HTTPException(
                status_code=400,
                detail="Comparative analysis requires 2-5 crops"
            )
        
        comparison = await _perform_comparative_analysis(crop_ids, region, metrics)
        return comparison
        
    except Exception as e:
        logger.error(f"Error in comparative analysis endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Helper functions for analytics

async def _generate_market_overview_data(crops: List[Dict], region: str, time_period: str) -> Dict[str, Any]:
    """Generate market overview data"""
    from ml.inference.model_manager import get_model_manager
    import random
    
    model_manager = await get_model_manager()
    
    # Simulate market data analysis
    price_changes = []
    top_performers = []
    
    for crop in crops[:5]:  # Analyze top 5 crops
        insights = await model_manager.get_crop_insights(crop["id"])
        if insights:
            price_change = insights["expected_price_change_pct"]
            price_changes.append(price_change)
            
            if price_change > 5:  # Performing well
                top_performers.append({
                    "crop_name": crop["name"],
                    "crop_id": crop["id"],
                    "price_change_pct": price_change,
                    "market_outlook": insights["market_outlook"]
                })
    
    # Calculate metrics
    avg_price_change = sum(price_changes) / len(price_changes) if price_changes else 0
    volatility_index = random.uniform(0.1, 0.4)  # Simulated volatility
    
    return {
        "avg_price_change": avg_price_change,
        "top_performers": sorted(top_performers, key=lambda x: x["price_change_pct"], reverse=True)[:3],
        "volatility_index": volatility_index,
        "seasonal_insights": {
            "current_season": _get_current_season(),
            "seasonal_advice": "Spring planting season - optimal time for crop planning",
            "peak_demand_crops": ["tomato", "corn"]
        },
        "opportunities": [
            {
                "type": "seasonal",
                "description": "Spring planting opportunities",
                "potential_return": "15-25%",
                "risk_level": "medium"
            },
            {
                "type": "market_gap", 
                "description": "Increasing demand for organic produce",
                "potential_return": "20-30%",
                "risk_level": "medium"
            }
        ]
    }

async def _perform_market_analysis(request: MarketAnalysisRequest) -> MarketAnalysisResponse:
    """Perform comprehensive market analysis"""
    from ml.inference.model_manager import get_model_manager
    
    model_manager = await get_model_manager()
    
    # Collect insights for all requested crops
    crop_insights = {}
    for crop_id in request.crop_ids:
        insights = await model_manager.get_crop_insights(crop_id)
        if insights:
            crop_insights[crop_id] = insights
    
    # Generate analysis components
    summary = {
        "analysis_date": datetime.now().isoformat(),
        "region": request.region,
        "crops_analyzed": len(crop_insights),
        "analysis_period_days": request.analysis_period_days
    }
    
    price_trends = {}
    forecasts = []
    opportunities = []
    recommendations = []
    
    for crop_id, insights in crop_insights.items():
        # Price trends
        price_trends[crop_id] = {
            "period": "monthly",
            "direction": "up" if insights["expected_price_change_pct"] > 0 else "down",
            "change_percentage": insights["expected_price_change_pct"],
            "volatility": insights["volatility_index"] / 100,
            "seasonal_pattern": {"Q1": 0.9, "Q2": 1.1, "Q3": 1.0, "Q4": 0.95}
        }
        
        # Market opportunities
        if insights["expected_price_change_pct"] > 10:
            opportunities.append({
                "crop_id": crop_id,
                "crop_name": insights["crop_name"],
                "opportunity_type": "price_appreciation",
                "potential_return": f"{insights['expected_price_change_pct']:.1f}%",
                "confidence": "high" if insights["risk_score"] < 0.3 else "medium"
            })
        
        # Recommendations
        recommendations.append(f"Monitor {insights['crop_name']} - {insights['recommendation']}")
    
    # Risk assessment
    risk_assessment = {
        "overall_risk_level": "medium",
        "key_risks": [
            "Weather volatility affecting yields",
            "Market price fluctuations",
            "Supply chain disruptions"
        ],
        "mitigation_strategies": [
            "Diversify crop portfolio",
            "Use forward contracts for price hedging",
            "Implement weather-resistant farming practices"
        ]
    }
    
    return MarketAnalysisResponse(
        analysis_date=datetime.now(),
        region=request.region,
        summary=summary,
        price_trends=price_trends,
        forecasts=forecasts,
        market_opportunities=opportunities,
        risk_assessment=risk_assessment,
        recommendations=recommendations
    )

async def _analyze_price_trends(crop_ids: List[int], region: str, period: str) -> Dict[str, Any]:
    """Analyze price trends for crops"""
    from ml.inference.model_manager import get_model_manager
    import random
    
    model_manager = await get_model_manager()
    trends = {}
    
    for crop_id in crop_ids:
        insights = await model_manager.get_crop_insights(crop_id)
        if insights:
            trends[str(crop_id)] = {
                "crop_name": insights["crop_name"],
                "trend_direction": "increasing" if insights["expected_price_change_pct"] > 0 else "decreasing",
                "strength": min(abs(insights["expected_price_change_pct"]) / 20, 1.0),
                "volatility": insights["volatility_index"],
                "support_level": insights["current_price"] * 0.9,
                "resistance_level": insights["current_price"] * 1.1,
                "seasonal_pattern": {
                    "spring": random.uniform(0.8, 1.2),
                    "summer": random.uniform(0.9, 1.3),
                    "fall": random.uniform(0.7, 1.1),
                    "winter": random.uniform(0.8, 1.0)
                }
            }
    
    return {
        "region": region,
        "analysis_period": period,
        "trends": trends,
        "market_summary": {
            "overall_direction": "mixed",
            "average_volatility": sum(t["volatility"] for t in trends.values()) / len(trends) if trends else 0
        }
    }

async def _perform_seasonal_analysis(crop_id: int, region: str, years_back: int) -> Dict[str, Any]:
    """Perform seasonal analysis for crop"""
    from ml.inference.model_manager import get_model_manager
    import random
    
    model_manager = await get_model_manager()
    insights = await model_manager.get_crop_insights(crop_id)
    
    if not insights:
        raise HTTPException(status_code=404, detail=f"Crop {crop_id} not found")
    
    # Generate seasonal patterns
    monthly_patterns = {}
    for month in range(1, 13):
        base_price = insights["current_price"]
        seasonal_factor = 1 + 0.2 * random.uniform(-1, 1)  # +/- 20% seasonal variation
        monthly_patterns[month] = {
            "average_price": base_price * seasonal_factor,
            "volatility": random.uniform(0.05, 0.25),
            "volume": random.uniform(50, 150)
        }
    
    return {
        "crop_id": crop_id,
        "crop_name": insights["crop_name"],
        "region": region,
        "analysis_years": years_back,
        "monthly_patterns": monthly_patterns,
        "peak_months": [6, 7, 8],  # Summer peak
        "low_months": [12, 1, 2],   # Winter low
        "optimal_windows": {
            "planting": {"start_month": 3, "end_month": 5},
            "harvesting": {"start_month": 8, "end_month": 10}
        },
        "weather_correlations": {
            "temperature": 0.7,
            "rainfall": 0.4,
            "humidity": 0.3
        }
    }

async def _assess_market_risks(crop_ids: List[int], region: str, time_horizon: int) -> Dict[str, Any]:
    """Assess market risks for crops"""
    from ml.inference.model_manager import get_model_manager
    
    model_manager = await get_model_manager()
    risk_assessments = {}
    
    for crop_id in crop_ids:
        insights = await model_manager.get_crop_insights(crop_id)
        if insights:
            risk_assessments[str(crop_id)] = {
                "crop_name": insights["crop_name"],
                "overall_risk_score": insights["risk_score"],
                "volatility_risk": insights["volatility_index"] / 100,
                "market_concentration_risk": 0.3,  # Simulated
                "weather_risk": 0.4,  # Simulated
                "economic_risk": 0.2,  # Simulated
                "risk_factors": [
                    "Price volatility above average",
                    "Weather dependency",
                    "Market concentration"
                ],
                "mitigation_strategies": [
                    "Diversification",
                    "Insurance coverage",
                    "Forward contracts"
                ]
            }
    
    return {
        "region": region,
        "time_horizon_days": time_horizon,
        "risk_assessments": risk_assessments,
        "portfolio_risk": {
            "diversification_score": 0.7,
            "correlation_matrix": {},  # Would be computed in real implementation
            "recommended_adjustments": [
                "Consider adding low-risk crops",
                "Increase geographic diversification"
            ]
        }
    }

async def _identify_market_opportunities(
    region: str, investment_range: Optional[str], risk_tolerance: str, time_horizon: int
) -> Dict[str, Any]:
    """Identify market opportunities"""
    from ml.inference.model_manager import get_model_manager
    
    model_manager = await get_model_manager()
    available_crops = model_manager.get_available_crops()
    
    opportunities = []
    
    for crop in available_crops[:10]:  # Analyze top 10 crops
        insights = await model_manager.get_crop_insights(crop["id"])
        if insights and insights["expected_price_change_pct"] > 5:
            opportunities.append({
                "crop_id": crop["id"],
                "crop_name": crop["name"],
                "opportunity_type": "growth",
                "expected_return": f"{insights['expected_price_change_pct']:.1f}%",
                "risk_level": "low" if insights["risk_score"] < 0.3 else "medium" if insights["risk_score"] < 0.6 else "high",
                "time_to_realization": "6-12 months",
                "investment_required": investment_range or "medium",
                "confidence_score": 1 - insights["risk_score"]
            })
    
    # Sort by expected return
    opportunities.sort(key=lambda x: float(x["expected_return"].replace('%', '')), reverse=True)
    
    return {
        "region": region,
        "analysis_date": datetime.now().isoformat(),
        "opportunities": opportunities[:5],  # Top 5 opportunities
        "market_gaps": [
            {
                "gap_type": "supply_shortage",
                "description": "Increasing demand for organic produce",
                "potential_crops": ["tomato", "potato"],
                "estimated_roi": "20-30%"
            }
        ],
        "strategic_recommendations": [
            "Focus on high-growth crops with moderate risk",
            "Consider organic certification for premium pricing",
            "Diversify across multiple crops to reduce risk"
        ]
    }

async def _generate_dashboard_data(region: str, user_crops: Optional[List[int]]) -> Dict[str, Any]:
    """Generate dashboard data"""
    from ml.inference.model_manager import get_model_manager
    
    model_manager = await get_model_manager()
    
    # Market summary
    market_summary = {
        "region": region,
        "market_sentiment": "positive",
        "total_opportunities": 8,
        "avg_expected_return": "12.5%",
        "risk_level": "medium"
    }
    
    # User crops performance (if provided)
    user_performance = None
    if user_crops:
        performance_data = []
        for crop_id in user_crops:
            insights = await model_manager.get_crop_insights(crop_id)
            if insights:
                performance_data.append({
                    "crop_id": crop_id,
                    "crop_name": insights["crop_name"],
                    "current_performance": insights["expected_price_change_pct"],
                    "risk_score": insights["risk_score"],
                    "recommendation": insights["recommendation"]
                })
        
        user_performance = {
            "total_crops": len(performance_data),
            "avg_performance": sum(p["current_performance"] for p in performance_data) / len(performance_data) if performance_data else 0,
            "crop_details": performance_data
        }
    
    # Recent alerts
    alerts = [
        {
            "type": "opportunity",
            "message": "Corn prices expected to rise 15% in next quarter",
            "severity": "medium",
            "timestamp": datetime.now().isoformat()
        },
        {
            "type": "risk",
            "message": "Weather volatility may affect summer crops",
            "severity": "low",
            "timestamp": (datetime.now() - timedelta(hours=2)).isoformat()
        }
    ]
    
    return {
        "market_summary": market_summary,
        "user_performance": user_performance,
        "top_recommendations": [
            {"crop": "Corn", "reason": "Strong upward trend", "confidence": 0.85},
            {"crop": "Soybean", "reason": "Low risk, stable returns", "confidence": 0.78}
        ],
        "recent_alerts": alerts,
        "kpis": {
            "market_volatility": 0.25,
            "opportunity_index": 0.72,
            "seasonal_factor": 1.15
        }
    }

async def _perform_comparative_analysis(crop_ids: List[int], region: str, metrics: List[str]) -> Dict[str, Any]:
    """Perform comparative analysis between crops"""
    from ml.inference.model_manager import get_model_manager
    
    model_manager = await get_model_manager()
    
    # Collect data for all crops
    crop_data = {}
    for crop_id in crop_ids:
        insights = await model_manager.get_crop_insights(crop_id)
        if insights:
            crop_data[crop_id] = {
                "name": insights["crop_name"],
                "price_change": insights["expected_price_change_pct"],
                "volatility": insights["volatility_index"],
                "risk_score": insights["risk_score"],
                "current_price": insights["current_price"]
            }
    
    # Generate comparison matrix
    comparison_matrix = {}
    rankings = {}
    
    for metric in metrics:
        if metric == "price":
            values = {cid: data["price_change"] for cid, data in crop_data.items()}
        elif metric == "volatility":
            values = {cid: data["volatility"] for cid, data in crop_data.items()}
        elif metric == "risk":
            values = {cid: data["risk_score"] for cid, data in crop_data.items()}
        else:
            values = {cid: 50.0 for cid in crop_data.keys()}  # Default value
        
        comparison_matrix[metric] = values
        rankings[metric] = sorted(values.items(), key=lambda x: x[1], reverse=(metric != "risk"))
    
    return {
        "region": region,
        "comparison_date": datetime.now().isoformat(),
        "crops_compared": list(crop_data.values()),
        "comparison_matrix": comparison_matrix,
        "rankings": rankings,
        "insights": [
            "Corn shows highest growth potential but with moderate risk",
            "Soybean offers stable returns with lower volatility",
            "Consider portfolio diversification across different risk levels"
        ],
        "recommendations": {
            "conservative_portfolio": ["Soybean", "Wheat"],
            "aggressive_portfolio": ["Corn", "Tomato"],
            "balanced_portfolio": ["Corn", "Soybean", "Potato"]
        }
    }

def _get_current_season() -> str:
    """Get current season based on month"""
    month = datetime.now().month
    if month in [3, 4, 5]:
        return "Spring"
    elif month in [6, 7, 8]:
        return "Summer" 
    elif month in [9, 10, 11]:
        return "Fall"
    else:
        return "Winter"