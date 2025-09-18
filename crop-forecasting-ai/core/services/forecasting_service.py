import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
import asyncio
import uuid

from core.models.forecast import (
    ForecastRequest, ForecastResultResponse, BatchForecastResponse,
    ForecastPoint, ForecastType, ModelType, TrendAnalysis, ForecastInsights
)
from core.models.crop import CropRecommendationRequest, CropRecommendation, CropRecommendationResponse
from ml.inference.model_manager import get_model_manager

logger = logging.getLogger(__name__)

class ForecastingService:
    """Core forecasting service that orchestrates ML models and business logic"""
    
    def __init__(self):
        self.model_manager = None
    
    async def _get_model_manager(self):
        """Get model manager instance"""
        if not self.model_manager:
            self.model_manager = await get_model_manager()
        return self.model_manager
    
    async def generate_single_forecast(
        self, 
        crop_id: int, 
        region: str,
        forecast_type: ForecastType = ForecastType.PRICE,
        forecast_horizon_days: int = 30,
        confidence_level: float = 0.95
    ) -> Optional[ForecastResultResponse]:
        """Generate forecast for a single crop"""
        
        try:
            model_manager = await self._get_model_manager()
            
            # Get forecast from ML model
            forecast_data = await model_manager.get_forecast(
                crop_id=crop_id,
                periods=forecast_horizon_days,
                include_components=True
            )
            
            if not forecast_data:
                logger.error(f"No forecast data available for crop {crop_id}")
                return None
            
            # Convert to forecast points
            forecast_points = []
            predictions = forecast_data.get("predictions", [])
            
            for pred in predictions:
                point = ForecastPoint(
                    date=datetime.fromisoformat(pred["date"].replace('Z', '')).date(),
                    predicted_value=pred["predicted_value"],
                    confidence_lower=pred.get("lower_bound"),
                    confidence_upper=pred.get("upper_bound")
                )
                forecast_points.append(point)
            
            # Calculate summary statistics
            values = [p.predicted_value for p in forecast_points]
            summary_stats = {
                "mean_value": sum(values) / len(values) if values else 0,
                "min_value": min(values) if values else 0,
                "max_value": max(values) if values else 0,
                "trend_slope": self._calculate_trend_slope(values),
                "volatility": self._calculate_volatility(values)
            }
            
            # Generate alerts
            alerts = self._generate_alerts(forecast_points, forecast_type)
            
            # Create response
            response = ForecastResultResponse(
                forecast_id=str(uuid.uuid4()),
                crop_id=crop_id,
                crop_name=forecast_data.get("crop_name", f"Crop {crop_id}"),
                region=region,
                forecast_type=forecast_type,
                model_type=ModelType.PROPHET,  # Default to Prophet
                forecast_date=datetime.now(),
                forecast_horizon_days=forecast_horizon_days,
                confidence_level=confidence_level,
                forecast_points=forecast_points,
                summary_statistics=summary_stats,
                alerts=alerts
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating forecast for crop {crop_id}: {e}")
            return None
    
    async def generate_batch_forecast(
        self, 
        request: ForecastRequest
    ) -> BatchForecastResponse:
        """Generate forecasts for multiple crops"""
        
        request_id = str(uuid.uuid4())
        forecasts = []
        failed_count = 0
        
        # Generate forecasts for each crop
        tasks = []
        for crop_id in request.crop_ids:
            task = self.generate_single_forecast(
                crop_id=crop_id,
                region=request.region,
                forecast_type=request.forecast_type,
                forecast_horizon_days=request.forecast_horizon_days,
                confidence_level=request.confidence_level
            )
            tasks.append(task)
        
        # Execute forecasts concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, Exception):
                failed_count += 1
                logger.error(f"Forecast task failed: {result}")
            elif result is not None:
                forecasts.append(result)
            else:
                failed_count += 1
        
        # Generate overall insights
        overall_insights = self._generate_overall_insights(forecasts, request.region)
        
        return BatchForecastResponse(
            request_id=request_id,
            forecast_date=datetime.now(),
            region=request.region,
            total_crops=len(request.crop_ids),
            successful_forecasts=len(forecasts),
            failed_forecasts=failed_count,
            forecasts=forecasts,
            overall_insights=overall_insights
        )
    
    async def get_crop_recommendations(
        self, 
        request: CropRecommendationRequest
    ) -> CropRecommendationResponse:
        """Generate crop recommendations based on forecasts and constraints"""
        
        try:
            model_manager = await self._get_model_manager()
            available_crops = model_manager.get_available_crops()
            
            recommendations = []
            
            # Get insights for each available crop
            for crop_info in available_crops:
                crop_id = crop_info["id"]
                
                # Get crop insights
                insights = await model_manager.get_crop_insights(crop_id)
                if not insights:
                    continue
                
                # Calculate recommendation score based on multiple factors
                score = self._calculate_recommendation_score(
                    insights, request, crop_info
                )
                
                if score > 0.3:  # Minimum threshold for recommendation
                    recommendation = CropRecommendation(
                        crop_name=crop_info["name"],
                        crop_id=crop_id,
                        confidence_score=score,
                        expected_profit_per_acre=self._estimate_profit_per_acre(insights, request),
                        estimated_yield_per_acre=self._estimate_yield(crop_info),
                        risk_level=self._assess_risk_level(insights["risk_score"]),
                        optimal_planting_date=self._parse_date(insights["optimal_timing"]["optimal_planting_date"]),
                        optimal_harvest_date=self._parse_date(insights["optimal_timing"]["optimal_selling_date"]),
                        market_demand_forecast=min(score + 0.1, 1.0),
                        reasons=self._generate_recommendation_reasons(insights, request),
                        considerations=self._generate_considerations(insights, request)
                    )
                    recommendations.append(recommendation)
            
            # Sort by confidence score
            recommendations.sort(key=lambda x: x.confidence_score, reverse=True)
            
            # Limit to top 5 recommendations
            recommendations = recommendations[:5]
            
            # Generate market overview and seasonal insights
            market_overview = self._generate_market_overview(available_crops)
            seasonal_insights = self._generate_seasonal_insights(datetime.now())
            
            return CropRecommendationResponse(
                location=request.location,
                analysis_date=datetime.now(),
                recommendations=recommendations,
                market_overview=market_overview,
                seasonal_insights=seasonal_insights
            )
            
        except Exception as e:
            logger.error(f"Error generating crop recommendations: {e}")
            raise
    
    async def analyze_trends(self, crop_id: int, region: str) -> Optional[TrendAnalysis]:
        """Analyze trends for a specific crop"""
        
        try:
            model_manager = await self._get_model_manager()
            insights = await model_manager.get_crop_insights(crop_id)
            
            if not insights:
                return None
            
            # Determine trend direction and strength
            price_change = insights["expected_price_change_pct"]
            volatility = insights["volatility_index"]
            
            if price_change > 10:
                trend_direction = "increasing"
                trend_strength = min(abs(price_change) / 20, 1.0)
            elif price_change < -10:
                trend_direction = "decreasing"  
                trend_strength = min(abs(price_change) / 20, 1.0)
            elif volatility > 20:
                trend_direction = "volatile"
                trend_strength = min(volatility / 30, 1.0)
            else:
                trend_direction = "stable"
                trend_strength = 1.0 - min(volatility / 20, 1.0)
            
            return TrendAnalysis(
                crop_id=crop_id,
                region=region,
                trend_direction=trend_direction,
                trend_strength=trend_strength,
                seasonality_detected=True,  # Assume seasonality for agricultural products
                seasonal_pattern={"spring": 0.8, "summer": 1.2, "fall": 1.0, "winter": 0.9},
                change_points=[],  # Would require more sophisticated analysis
                volatility_index=volatility / 100  # Normalize to 0-1
            )
            
        except Exception as e:
            logger.error(f"Error analyzing trends for crop {crop_id}: {e}")
            return None
    
    def _calculate_trend_slope(self, values: List[float]) -> float:
        """Calculate the slope of the trend line"""
        if len(values) < 2:
            return 0.0
        
        n = len(values)
        x = list(range(n))
        
        # Simple linear regression slope
        sum_x = sum(x)
        sum_y = sum(values)
        sum_xy = sum(x[i] * values[i] for i in range(n))
        sum_x2 = sum(x[i] ** 2 for i in range(n))
        
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
        return slope
    
    def _calculate_volatility(self, values: List[float]) -> float:
        """Calculate volatility as coefficient of variation"""
        if len(values) < 2:
            return 0.0
        
        mean_val = sum(values) / len(values)
        variance = sum((x - mean_val) ** 2 for x in values) / len(values)
        std_dev = variance ** 0.5
        
        return (std_dev / mean_val) * 100 if mean_val != 0 else 0.0
    
    def _generate_alerts(self, forecast_points: List[ForecastPoint], forecast_type: ForecastType) -> List[str]:
        """Generate alerts based on forecast data"""
        alerts = []
        values = [p.predicted_value for p in forecast_points]
        
        if not values:
            return alerts
        
        # Price spike alert
        if forecast_type == ForecastType.PRICE:
            max_val = max(values)
            min_val = min(values)
            if (max_val - min_val) / min_val > 0.3:  # 30% price swing
                alerts.append(f"High price volatility expected - up to {((max_val - min_val) / min_val * 100):.1f}% variation")
        
        # Trend alerts
        trend_slope = self._calculate_trend_slope(values)
        if trend_slope > 0.1:
            alerts.append("Strong upward trend detected - consider strategic planning")
        elif trend_slope < -0.1:
            alerts.append("Declining trend detected - monitor market conditions")
        
        return alerts
    
    def _generate_overall_insights(self, forecasts: List[ForecastResultResponse], region: str) -> Dict[str, Any]:
        """Generate overall insights from multiple forecasts"""
        if not forecasts:
            return {}
        
        # Calculate average trends
        trends = []
        volatilities = []
        
        for forecast in forecasts:
            if forecast.summary_statistics:
                trends.append(forecast.summary_statistics.get("trend_slope", 0))
                volatilities.append(forecast.summary_statistics.get("volatility", 0))
        
        avg_trend = sum(trends) / len(trends) if trends else 0
        avg_volatility = sum(volatilities) / len(volatilities) if volatilities else 0
        
        return {
            "region": region,
            "crops_analyzed": len(forecasts),
            "average_trend": avg_trend,
            "average_volatility": avg_volatility,
            "market_sentiment": "bullish" if avg_trend > 0.05 else "bearish" if avg_trend < -0.05 else "neutral",
            "risk_level": "high" if avg_volatility > 20 else "medium" if avg_volatility > 10 else "low"
        }
    
    def _calculate_recommendation_score(
        self, 
        insights: Dict[str, Any], 
        request: CropRecommendationRequest,
        crop_info: Dict[str, Any]
    ) -> float:
        """Calculate recommendation score based on multiple factors"""
        
        score = 0.0
        
        # Price trend factor (40% weight)
        price_change = insights["expected_price_change_pct"]
        if price_change > 0:
            score += 0.4 * min(price_change / 20, 1.0)
        
        # Risk factor (30% weight) - lower risk is better
        risk_score = insights["risk_score"]
        if request.risk_tolerance == "low" and risk_score < 0.3:
            score += 0.3
        elif request.risk_tolerance == "medium" and risk_score < 0.6:
            score += 0.25
        elif request.risk_tolerance == "high":
            score += 0.2
        
        # Market outlook factor (20% weight)
        outlook = insights["market_outlook"]
        if "bullish" in outlook.lower():
            score += 0.2
        elif "optimistic" in outlook.lower():
            score += 0.15
        elif "neutral" in outlook.lower():
            score += 0.1
        
        # Preferred crops bonus (10% weight)
        if request.preferred_crops and crop_info["name"].lower() in [c.lower() for c in request.preferred_crops]:
            score += 0.1
        
        return min(score, 1.0)
    
    def _estimate_profit_per_acre(self, insights: Dict[str, Any], request: CropRecommendationRequest) -> float:
        """Estimate profit per acre based on price forecast"""
        current_price = insights["current_price"]
        price_change = insights["expected_price_change_pct"]
        
        # Simple profit estimation (would be more sophisticated in real implementation)
        expected_price = current_price * (1 + price_change / 100)
        estimated_yield = 100  # Default yield assumption
        estimated_costs = expected_price * estimated_yield * 0.6  # Assume 60% costs
        
        return max(expected_price * estimated_yield - estimated_costs, 0)
    
    def _estimate_yield(self, crop_info: Dict[str, Any]) -> float:
        """Estimate yield per acre for crop"""
        # Default yield estimates (would come from database in real implementation)
        default_yields = {
            "corn": 180.0,
            "wheat": 45.0,
            "soybean": 50.0,
            "tomato": 25.0,
            "potato": 400.0
        }
        
        crop_name = crop_info["name"].lower()
        return default_yields.get(crop_name, 100.0)
    
    def _assess_risk_level(self, risk_score: float) -> str:
        """Convert risk score to risk level"""
        if risk_score < 0.3:
            return "Low"
        elif risk_score < 0.7:
            return "Medium"
        else:
            return "High"
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse date string to datetime"""
        try:
            return datetime.fromisoformat(date_str.replace('Z', ''))
        except:
            return None
    
    def _generate_recommendation_reasons(self, insights: Dict[str, Any], request: CropRecommendationRequest) -> List[str]:
        """Generate reasons for recommendation"""
        reasons = []
        
        if insights["expected_price_change_pct"] > 5:
            reasons.append(f"Expected price increase of {insights['expected_price_change_pct']:.1f}%")
        
        if insights["risk_score"] < 0.3:
            reasons.append("Low market risk profile")
        
        if "bullish" in insights["market_outlook"].lower():
            reasons.append("Positive market outlook")
        
        if not reasons:
            reasons.append("Stable market conditions expected")
        
        return reasons
    
    def _generate_considerations(self, insights: Dict[str, Any], request: CropRecommendationRequest) -> List[str]:
        """Generate considerations for recommendation"""
        considerations = []
        
        if insights["volatility_index"] > 15:
            considerations.append("Monitor market volatility closely")
        
        considerations.append("Ensure adequate water supply for optimal yield")
        considerations.append("Consider local soil conditions and climate")
        
        if insights["risk_score"] > 0.5:
            considerations.append("Higher risk crop - consider diversification")
        
        return considerations
    
    def _generate_market_overview(self, crops: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate market overview"""
        return {
            "total_crops_available": len(crops),
            "market_conditions": "Favorable for agricultural planning",
            "seasonal_factors": "Spring planting season approaching",
            "economic_indicators": "Stable commodity markets"
        }
    
    def _generate_seasonal_insights(self, current_date: datetime) -> Dict[str, Any]:
        """Generate seasonal insights"""
        month = current_date.month
        
        if month in [3, 4, 5]:  # Spring
            season = "Spring"
            insights = "Optimal planting season for most crops"
        elif month in [6, 7, 8]:  # Summer
            season = "Summer"
            insights = "Growing season - monitor weather conditions"
        elif month in [9, 10, 11]:  # Fall
            season = "Fall"
            insights = "Harvest season for many crops"
        else:  # Winter
            season = "Winter"
            insights = "Planning season for next year's crops"
        
        return {
            "current_season": season,
            "seasonal_advice": insights,
            "optimal_crops_for_season": self._get_seasonal_crops(month)
        }
    
    def _get_seasonal_crops(self, month: int) -> List[str]:
        """Get optimal crops for current season"""
        if month in [3, 4, 5]:  # Spring
            return ["Corn", "Wheat", "Potato"]
        elif month in [6, 7, 8]:  # Summer
            return ["Tomato", "Soybean"]
        elif month in [9, 10, 11]:  # Fall
            return ["Winter Wheat"]
        else:  # Winter
            return ["Planning Phase"]

# Global service instance
forecasting_service = ForecastingService()