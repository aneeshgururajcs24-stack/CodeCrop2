import asyncio
import logging
import pickle
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
import pandas as pd
import numpy as np

from app.config import settings
from ml.models.prophet_forecaster import ProphetForecaster, MultiCropForecaster, generate_sample_crop_data

logger = logging.getLogger(__name__)

class ModelManager:
    """Centralized model management for inference"""
    
    def __init__(self, model_path: str = None):
        self.model_path = Path(model_path or settings.MODEL_PATH)
        self.model_path.mkdir(parents=True, exist_ok=True)
        
        self.models: Dict[str, Any] = {}
        self.model_metadata: Dict[str, Dict] = {}
        self.forecasters: Dict[int, ProphetForecaster] = {}  # crop_id -> forecaster
        
        # Initialize multi-crop forecaster
        self.multi_forecaster = MultiCropForecaster()
        self.is_initialized = False
    
    async def load_models(self) -> bool:
        """Load all available models"""
        try:
            # Load model metadata
            await self._load_model_metadata()
            
            # Load pre-trained models if available
            await self._load_pretrained_models()
            
            # If no models found, initialize with sample data
            if not self.forecasters:
                await self._initialize_with_sample_data()
            
            self.is_initialized = True
            logger.info(f"ModelManager initialized with {len(self.forecasters)} crop models")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            return False
    
    async def _load_model_metadata(self) -> None:
        """Load model metadata from disk"""
        metadata_file = self.model_path / "metadata.json"
        
        if metadata_file.exists():
            try:
                with open(metadata_file, 'r') as f:
                    self.model_metadata = json.load(f)
                logger.info("Loaded model metadata")
            except Exception as e:
                logger.warning(f"Failed to load metadata: {e}")
                self.model_metadata = {}
        else:
            self.model_metadata = {}
    
    async def _load_pretrained_models(self) -> None:
        """Load pre-trained models from disk"""
        model_files = list(self.model_path.glob("crop_*.pkl"))
        
        for model_file in model_files:
            try:
                crop_id = int(model_file.stem.split('_')[1])
                
                with open(model_file, 'rb') as f:
                    model_data = pickle.load(f)
                
                forecaster = ProphetForecaster()
                forecaster.model = model_data.get('model')
                forecaster.is_fitted = model_data.get('is_fitted', False)
                
                if forecaster.is_fitted:
                    self.forecasters[crop_id] = forecaster
                    logger.info(f"Loaded model for crop {crop_id}")
                
            except Exception as e:
                logger.warning(f"Failed to load model {model_file}: {e}")
    
    async def _initialize_with_sample_data(self) -> None:
        """Initialize models with sample data for demo purposes"""
        logger.info("Initializing models with sample data...")
        
        # Sample crops with realistic data
        sample_crops = [
            {"id": 1, "name": "Corn", "base_price": 4.5},
            {"id": 2, "name": "Wheat", "base_price": 6.0},
            {"id": 3, "name": "Soybean", "base_price": 13.0},
            {"id": 4, "name": "Tomato", "base_price": 1200.0},  # per ton
            {"id": 5, "name": "Potato", "base_price": 350.0}     # per ton
        ]
        
        for crop_info in sample_crops:
            try:
                # Generate sample data
                data = self._generate_realistic_crop_data(
                    crop_info["name"], 
                    crop_info["base_price"],
                    periods=800
                )
                
                # Train forecaster
                forecaster = ProphetForecaster()
                prepared_data = forecaster.prepare_data(data, 'price', 'date')
                
                if len(prepared_data) >= 50:  # Minimum data requirement
                    forecaster.fit(prepared_data)
                    self.forecasters[crop_info["id"]] = forecaster
                    
                    # Save model metadata
                    self.model_metadata[str(crop_info["id"])] = {
                        "crop_name": crop_info["name"],
                        "last_trained": datetime.now().isoformat(),
                        "data_points": len(prepared_data),
                        "model_type": "prophet"
                    }
                    
                    logger.info(f"Initialized model for {crop_info['name']}")
                
            except Exception as e:
                logger.error(f"Failed to initialize model for {crop_info['name']}: {e}")
        
        # Save metadata
        await self._save_model_metadata()
    
    def _generate_realistic_crop_data(
        self, 
        crop_name: str, 
        base_price: float, 
        periods: int = 800
    ) -> pd.DataFrame:
        """Generate realistic crop price data with seasonality and trends"""
        
        start_date = datetime.now() - timedelta(days=periods)
        dates = pd.date_range(start=start_date, periods=periods, freq='D')
        
        # Create realistic price patterns
        t = np.arange(periods)
        
        # Base trend (slight increase over time)
        trend = base_price + (t / periods) * base_price * 0.1
        
        # Seasonal components
        yearly_season = 0.15 * base_price * np.sin(2 * np.pi * t / 365.25)
        
        # Market cycles (random economic cycles)
        cycle_period = np.random.randint(200, 400)
        market_cycle = 0.1 * base_price * np.sin(2 * np.pi * t / cycle_period)
        
        # Weather events (random spikes)
        weather_events = np.zeros(periods)
        event_indices = np.random.choice(periods, size=periods//100, replace=False)
        weather_events[event_indices] = np.random.normal(0, 0.2 * base_price, len(event_indices))
        
        # Random noise
        noise = np.random.normal(0, 0.05 * base_price, periods)
        
        # Combine all components
        prices = trend + yearly_season + market_cycle + weather_events + noise
        
        # Ensure prices are positive
        prices = np.maximum(prices, base_price * 0.3)
        
        # Add volatility clustering (realistic market behavior)
        volatility = np.abs(np.random.normal(0, 0.02, periods))
        for i in range(1, periods):
            if np.random.random() < 0.1:  # 10% chance of volatility spike
                volatility[i:i+5] *= 3  # Increase volatility for next 5 days
        
        prices += volatility * prices
        
        return pd.DataFrame({
            'date': dates,
            'price': prices,
            'crop_name': crop_name
        })
    
    async def get_forecast(
        self, 
        crop_id: int, 
        periods: int = 30,
        include_components: bool = False
    ) -> Optional[Dict[str, Any]]:
        """Generate forecast for a specific crop"""
        
        if not self.is_initialized:
            await self.load_models()
        
        if crop_id not in self.forecasters:
            logger.error(f"No model available for crop {crop_id}")
            return None
        
        try:
            forecaster = self.forecasters[crop_id]
            
            # Generate forecast
            forecast_df = forecaster.predict(periods=periods)
            
            # Convert to dict format
            forecast_data = {
                "crop_id": crop_id,
                "crop_name": self.model_metadata.get(str(crop_id), {}).get("crop_name", f"Crop {crop_id}"),
                "forecast_date": datetime.now().isoformat(),
                "periods": periods,
                "predictions": []
            }
            
            for _, row in forecast_df.iterrows():
                forecast_data["predictions"].append({
                    "date": row['date'].isoformat() if hasattr(row['date'], 'isoformat') else str(row['date']),
                    "predicted_value": float(row['predicted_value']),
                    "lower_bound": float(row['lower_bound']) if 'lower_bound' in row else None,
                    "upper_bound": float(row['upper_bound']) if 'upper_bound' in row else None
                })
            
            # Add components if requested
            if include_components:
                components = forecaster.get_components()
                if components is not None:
                    forecast_data["components"] = components.to_dict('records')
            
            # Add model info
            forecast_data["model_info"] = self.model_metadata.get(str(crop_id), {})
            
            return forecast_data
            
        except Exception as e:
            logger.error(f"Error generating forecast for crop {crop_id}: {e}")
            return None
    
    async def get_batch_forecast(
        self, 
        crop_ids: List[int], 
        periods: int = 30
    ) -> Dict[int, Dict[str, Any]]:
        """Generate forecasts for multiple crops"""
        
        forecasts = {}
        
        for crop_id in crop_ids:
            forecast = await self.get_forecast(crop_id, periods)
            if forecast:
                forecasts[crop_id] = forecast
        
        return forecasts
    
    async def get_crop_insights(self, crop_id: int) -> Optional[Dict[str, Any]]:
        """Get insights and analytics for a specific crop"""
        
        if crop_id not in self.forecasters:
            return None
        
        try:
            # Get forecast
            forecast = await self.get_forecast(crop_id, periods=90, include_components=True)
            
            if not forecast:
                return None
            
            predictions = forecast["predictions"]
            
            # Calculate insights
            current_price = predictions[0]["predicted_value"]
            future_prices = [p["predicted_value"] for p in predictions]
            
            # Price trend analysis
            price_change = (future_prices[-1] - current_price) / current_price * 100
            volatility = np.std(future_prices) / np.mean(future_prices) * 100
            
            # Determine trend direction
            if price_change > 5:
                trend = "increasing"
            elif price_change < -5:
                trend = "decreasing"
            else:
                trend = "stable"
            
            # Risk assessment
            risk_score = min(volatility / 20, 1.0)  # Normalize to 0-1
            
            insights = {
                "crop_id": crop_id,
                "crop_name": forecast["crop_name"],
                "current_price": current_price,
                "expected_price_change_pct": round(price_change, 2),
                "trend_direction": trend,
                "volatility_index": round(volatility, 2),
                "risk_score": round(risk_score, 3),
                "recommendation": self._generate_recommendation(price_change, volatility, trend),
                "optimal_timing": self._calculate_optimal_timing(predictions),
                "market_outlook": self._assess_market_outlook(future_prices)
            }
            
            return insights
            
        except Exception as e:
            logger.error(f"Error generating insights for crop {crop_id}: {e}")
            return None
    
    def _generate_recommendation(self, price_change: float, volatility: float, trend: str) -> str:
        """Generate actionable recommendation based on forecast"""
        
        if trend == "increasing" and volatility < 15:
            return "Strong buy signal - prices expected to rise with low volatility"
        elif trend == "increasing" and volatility >= 15:
            return "Cautious buy - prices rising but market volatile"
        elif trend == "decreasing" and volatility < 15:
            return "Consider selling - stable downward trend expected"
        elif trend == "decreasing" and volatility >= 15:
            return "Hold position - volatile declining market, wait for stability"
        else:
            return "Neutral - stable prices expected, good for planned production"
    
    def _calculate_optimal_timing(self, predictions: List[Dict]) -> Dict[str, str]:
        """Calculate optimal planting and selling times"""
        
        prices = [p["predicted_value"] for p in predictions]
        dates = [p["date"] for p in predictions]
        
        # Find peak price in forecast period
        max_price_idx = np.argmax(prices)
        optimal_sell_date = dates[max_price_idx]
        
        # Optimal planting is typically 90-120 days before peak
        optimal_plant_date = (datetime.fromisoformat(optimal_sell_date.replace('Z', '')) - timedelta(days=105)).isoformat()
        
        return {
            "optimal_planting_date": optimal_plant_date,
            "optimal_selling_date": optimal_sell_date
        }
    
    def _assess_market_outlook(self, future_prices: List[float]) -> str:
        """Assess overall market outlook"""
        
        price_trend = np.polyfit(range(len(future_prices)), future_prices, 1)[0]
        volatility = np.std(future_prices) / np.mean(future_prices)
        
        if price_trend > 0 and volatility < 0.1:
            return "Bullish - steady price increases expected"
        elif price_trend > 0 and volatility >= 0.1:
            return "Cautiously optimistic - rising prices but volatile"
        elif price_trend < 0 and volatility < 0.1:
            return "Bearish - steady price decline expected"
        elif price_trend < 0 and volatility >= 0.1:
            return "Uncertain - declining prices with high volatility"
        else:
            return "Neutral - stable market conditions expected"
    
    async def _save_model_metadata(self) -> None:
        """Save model metadata to disk"""
        try:
            metadata_file = self.model_path / "metadata.json"
            with open(metadata_file, 'w') as f:
                json.dump(self.model_metadata, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save metadata: {e}")
    
    async def save_model(self, crop_id: int) -> bool:
        """Save a trained model to disk"""
        if crop_id not in self.forecasters:
            return False
        
        try:
            model_file = self.model_path / f"crop_{crop_id}.pkl"
            
            model_data = {
                'model': self.forecasters[crop_id].model,
                'is_fitted': self.forecasters[crop_id].is_fitted,
                'saved_date': datetime.now().isoformat()
            }
            
            with open(model_file, 'wb') as f:
                pickle.dump(model_data, f)
            
            logger.info(f"Saved model for crop {crop_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save model for crop {crop_id}: {e}")
            return False
    
    def get_available_crops(self) -> List[Dict[str, Any]]:
        """Get list of available crops with models"""
        crops = []
        
        for crop_id, metadata in self.model_metadata.items():
            if int(crop_id) in self.forecasters:
                crops.append({
                    "id": int(crop_id),
                    "name": metadata.get("crop_name", f"Crop {crop_id}"),
                    "last_trained": metadata.get("last_trained"),
                    "data_points": metadata.get("data_points", 0),
                    "model_type": metadata.get("model_type", "unknown")
                })
        
        return crops

# Global model manager instance
model_manager = ModelManager()

async def get_model_manager() -> ModelManager:
    """Get the global model manager instance"""
    if not model_manager.is_initialized:
        await model_manager.load_models()
    return model_manager