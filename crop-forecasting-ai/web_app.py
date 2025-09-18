from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Dict, Any
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.linear_model import LinearRegression
import json

app = FastAPI(title="Crop Forecasting AI", version="1.0.0")

# Templates
templates = Jinja2Templates(directory="templates")

# Simple data models (keeping for API compatibility)
class ForecastRequest(BaseModel):
    crop_name: str
    days: int = 30
    region: str = "US"

class CropRecommendationRequest(BaseModel):
    location: str
    farm_size_acres: float
    budget: str = "medium"
    risk_tolerance: str = "medium"

class ForecastResponse(BaseModel):
    crop_name: str
    region: str
    forecast_data: List[Dict[str, Any]]
    insights: Dict[str, Any]

# Simple ML model (same as before)
class SimpleForecastModel:
    def __init__(self):
        self.models = {}
        self.crop_data = self._generate_sample_data()
        self._train_models()

    def _generate_sample_data(self):
        """Generate realistic sample data for 5 major Indian crops"""
        crops = {
            "rice": {"base_price": 2500, "volatility": 0.12, "trend": 0.03},  # ₹/quintal
            "wheat": {"base_price": 2200, "volatility": 0.15, "trend": 0.02},  # ₹/quintal
            "sugarcane": {"base_price": 350, "volatility": 0.18, "trend": 0.04},  # ₹/quintal
            "cotton": {"base_price": 6500, "volatility": 0.22, "trend": 0.05},  # ₹/quintal
            "pulses": {"base_price": 8500, "volatility": 0.25, "trend": 0.03}  # ₹/quintal (arhar/tur dal)
        }

        data = {}
        for crop, params in crops.items():
            # Generate 2 years of daily data
            dates = pd.date_range(start='2022-01-01', end='2023-12-31', freq='D')
            n_days = len(dates)

            # Create realistic price series
            trend = np.linspace(0, params["trend"] * params["base_price"] * n_days / 365, n_days)
            seasonal = params["base_price"] * 0.1 * np.sin(2 * np.pi * np.arange(n_days) / 365.25)
            noise = np.random.normal(0, params["volatility"] * params["base_price"], n_days)

            prices = params["base_price"] + trend + seasonal + noise
            prices = np.maximum(prices, params["base_price"] * 0.5)  # Floor price

            data[crop] = pd.DataFrame({
                'date': dates,
                'price': prices,
                'demand_index': np.random.uniform(0.7, 1.3, n_days),
                'supply_index': np.random.uniform(0.8, 1.2, n_days)
            })

        return data

    def _train_models(self):
        """Train simple linear regression models for each crop"""
        for crop, df in self.crop_data.items():
            # Use last 90 days for training
            train_data = df.tail(90).copy()

            # Simple features: day number, month, demand/supply ratio
            train_data['day_num'] = range(len(train_data))
            train_data['month'] = train_data['date'].dt.month
            train_data['demand_supply_ratio'] = train_data['demand_index'] / train_data['supply_index']

            X = train_data[['day_num', 'month', 'demand_supply_ratio']]
            y = train_data['price']

            model = LinearRegression()
            model.fit(X, y)
            self.models[crop] = {
                'model': model,
                'last_day': len(train_data),
                'last_price': train_data['price'].iloc[-1],
                'avg_price': train_data['price'].mean(),
                'volatility': train_data['price'].std() / train_data['price'].mean()
            }

    def predict(self, crop_name: str, days: int = 30):
        """Generate price forecast for crop"""
        crop_name = crop_name.lower()
        if crop_name not in self.models:
            raise ValueError(f"Crop {crop_name} not supported. Available: {list(self.models.keys())}")

        model_info = self.models[crop_name]
        model = model_info['model']

        # Generate future features
        future_days = range(model_info['last_day'], model_info['last_day'] + days)
        future_dates = [datetime.now() + timedelta(days=i) for i in range(days)]

        # Simple feature generation for future
        future_features = []
        for i, day_num in enumerate(future_days):
            month = future_dates[i].month
            # Assume demand/supply ratio stays around 1.0 with small variation
            demand_supply = np.random.normal(1.0, 0.1)
            future_features.append([day_num, month, demand_supply])

        # Convert to DataFrame to match training feature names
        future_df = pd.DataFrame(future_features, columns=['day_num', 'month', 'demand_supply_ratio'])

        # Predict prices
        predicted_prices = model.predict(future_df)

        # Add some realistic uncertainty
        uncertainty = model_info['volatility'] * model_info['avg_price'] * 0.1
        lower_bound = predicted_prices - 1.96 * uncertainty
        upper_bound = predicted_prices + 1.96 * uncertainty

        # Format results
        forecast_data = []
        for i, price in enumerate(predicted_prices):
            forecast_data.append({
                "date": future_dates[i].strftime("%Y-%m-%d"),
                "predicted_price": round(float(price), 2),
                "lower_bound": round(float(lower_bound[i]), 2),
                "upper_bound": round(float(upper_bound[i]), 2)
            })

        # Calculate insights
        price_change = (predicted_prices[-1] - model_info['last_price']) / model_info['last_price'] * 100
        avg_predicted = np.mean(predicted_prices)

        insights = {
            "current_price": round(model_info['last_price'], 2),
            "avg_forecast_price": round(float(avg_predicted), 2),
            "price_change_pct": round(price_change, 1),
            "trend": "increasing" if price_change > 2 else "decreasing" if price_change < -2 else "stable",
            "volatility": round(model_info['volatility'] * 100, 1),
            "risk_level": "high" if model_info['volatility'] > 0.2 else "medium" if model_info['volatility'] > 0.1 else "low",
            "recommendation": self._get_recommendation(price_change, model_info['volatility'])
        }

        return forecast_data, insights

    def _get_recommendation(self, price_change, volatility):
        """Generate simple recommendation"""
        if price_change > 5 and volatility < 0.15:
            return "Strong buy - prices rising with low risk"
        elif price_change > 5:
            return "Cautious buy - prices rising but volatile"
        elif price_change < -5 and volatility < 0.15:
            return "Consider selling - stable decline expected"
        elif abs(price_change) < 2:
            return "Hold - stable prices expected"
        else:
            return "Monitor closely - uncertain market conditions"

# Initialize model
forecasting_model = SimpleForecastModel()

# HTML Web Routes
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("home.html", {"request": request})

@app.get("/crops", response_class=HTMLResponse)
def crops_page(request: Request):
    crops = list(forecasting_model.models.keys())
    crop_info = []

    for crop in crops:
        model_info = forecasting_model.models[crop]
        crop_info.append({
            "name": crop.title(),
            "current_price": round(model_info['last_price'], 2),
            "volatility": round(model_info['volatility'] * 100, 1),
            "risk_level": "high" if model_info['volatility'] > 0.2 else "medium" if model_info['volatility'] > 0.1 else "low"
        })

    return templates.TemplateResponse("crops.html", {
        "request": request,
        "crops": crop_info,
        "total_crops": len(crops)
    })

@app.get("/forecast", response_class=HTMLResponse)
def forecast_form(request: Request):
    crops = list(forecasting_model.models.keys())
    return templates.TemplateResponse("forecast_form.html", {
        "request": request,
        "crops": crops
    })

@app.post("/forecast", response_class=HTMLResponse)
def forecast_result(request: Request, crop_name: str = Form(...), days: int = Form(30)):
    try:
        forecast_data, insights = forecasting_model.predict(crop_name, days)

        return templates.TemplateResponse("forecast_result.html", {
            "request": request,
            "crop_name": crop_name.title(),
            "days": days,
            "forecast_data": forecast_data[:7],  # First 7 days
            "total_forecasts": len(forecast_data),
            "insights": insights
        })
    except ValueError as e:
        return templates.TemplateResponse("error.html", {
            "request": request,
            "error": str(e)
        })

@app.get("/recommend", response_class=HTMLResponse)
def recommend_form(request: Request):
    return templates.TemplateResponse("recommend_form.html", {"request": request})

@app.post("/recommend", response_class=HTMLResponse)
def recommend_result(
    request: Request,
    location: str = Form(...),
    farm_size: float = Form(...),
    budget: str = Form(...),
    risk_tolerance: str = Form(...)
):
    try:
        # Simple recommendation logic
        recommendations = []

        for crop, model_info in forecasting_model.models.items():
            # Get forecast for next 90 days
            forecast_data, insights = forecasting_model.predict(crop, 90)

            # Calculate recommendation score
            score = 0.5  # Base score

            # Price trend factor
            if insights["price_change_pct"] > 0:
                score += 0.2

            # Risk matching
            crop_risk = insights["risk_level"]
            if (risk_tolerance == "low" and crop_risk == "low") or \
               (risk_tolerance == "medium" and crop_risk in ["low", "medium"]) or \
               (risk_tolerance == "high"):
                score += 0.2

            # Budget consideration (simplified) - adjusted for Indian pricing
            if budget == "low" and model_info['last_price'] < 3000:
                score += 0.1
            elif budget == "medium":
                score += 0.1
            elif budget == "high" and model_info['last_price'] > 5000:
                score += 0.1

            recommendations.append({
                "crop_name": crop.title(),
                "score": round(score, 2),
                "expected_price_change": insights["price_change_pct"],
                "risk_level": insights["risk_level"],
                "current_price": insights["current_price"],
                "recommendation": insights["recommendation"],
                "estimated_profit_per_acre": round(farm_size * insights["current_price"] * 0.05, 0)  # Adjusted profit margin for Indian farming
            })

        # Sort by score and return top 3
        recommendations.sort(key=lambda x: x["score"], reverse=True)
        top_recommendations = recommendations[:3]

        return templates.TemplateResponse("recommend_result.html", {
            "request": request,
            "location": location,
            "farm_size": farm_size,
            "budget": budget,
            "risk_tolerance": risk_tolerance,
            "recommendations": top_recommendations
        })

    except Exception as e:
        return templates.TemplateResponse("error.html", {
            "request": request,
            "error": str(e)
        })

@app.get("/market", response_class=HTMLResponse)
def market_overview(request: Request):
    try:
        overview = {
            "market_sentiment": "cautiously optimistic",
            "total_crops_tracked": len(forecasting_model.models),
            "top_performers": [],
            "market_alerts": []
        }

        # Calculate performance for each crop
        performances = []
        for crop, model_info in forecasting_model.models.items():
            _, insights = forecasting_model.predict(crop, 30)
            performances.append({
                "crop": crop.title(),
                "price_change": insights["price_change_pct"],
                "risk": insights["risk_level"]
            })

        # Sort by performance
        performances.sort(key=lambda x: x["price_change"], reverse=True)
        overview["top_performers"] = performances[:3]

        # Generate alerts
        for perf in performances:
            if perf["price_change"] > 10:
                overview["market_alerts"].append(f"{perf['crop']} showing strong growth potential (+{perf['price_change']:.1f}%)")
            elif perf["price_change"] < -10:
                overview["market_alerts"].append(f"{perf['crop']} declining - monitor closely ({perf['price_change']:.1f}%)")

        return templates.TemplateResponse("market.html", {
            "request": request,
            "overview": overview
        })

    except Exception as e:
        return templates.TemplateResponse("error.html", {
            "request": request,
            "error": str(e)
        })

# Keep JSON API endpoints for compatibility (existing endpoints stay the same)
@app.post("/api/forecast", response_model=ForecastResponse)
def forecast_crop(request: ForecastRequest):
    """Generate price forecast for a crop (JSON API)"""
    try:
        forecast_data, insights = forecasting_model.predict(request.crop_name, request.days)

        return ForecastResponse(
            crop_name=request.crop_name.title(),
            region=request.region,
            forecast_data=forecast_data,
            insights=insights
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Forecasting error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)