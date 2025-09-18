#!/usr/bin/env python3
"""
Formatted demo script for the Crop Forecasting API
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def pretty_print_json(data, title=""):
    if title:
        print(f"\n=== {title} ===")
    print(json.dumps(data, indent=2))

def demo_api():
    print("Crop Forecasting AI - Demo")
    print("=" * 50)

    # Test 1: Check server status
    try:
        response = requests.get(f"{BASE_URL}/")
        pretty_print_json(response.json(), "Server Status")
    except requests.exceptions.ConnectionError:
        print("❌ Server not running. Please start with: python app.py")
        return

    # Test 2: Get available crops
    response = requests.get(f"{BASE_URL}/available-crops")
    crops_data = response.json()
    pretty_print_json(crops_data, "Available Crops")

    # Test 3: Forecast a crop
    forecast_request = {
        "crop_name": "corn",
        "days": 7,
        "region": "US"
    }

    response = requests.post(f"{BASE_URL}/forecast", json=forecast_request)
    forecast_data = response.json()

    # Show only insights and first few forecasts
    demo_forecast = {
        "crop_name": forecast_data["crop_name"],
        "region": forecast_data["region"],
        "sample_forecast": forecast_data["forecast_data"][:3],  # First 3 days
        "insights": forecast_data["insights"]
    }
    pretty_print_json(demo_forecast, "7-Day Corn Forecast (Sample)")

    # Test 4: Get crop recommendations
    recommendation_request = {
        "location": "Iowa",
        "farm_size_acres": 100,
        "budget": "medium",
        "risk_tolerance": "medium"
    }

    response = requests.post(f"{BASE_URL}/recommend-crops", json=recommendation_request)
    recommendations = response.json()
    pretty_print_json(recommendations, "Crop Recommendations")

    # Test 5: Market overview
    response = requests.get(f"{BASE_URL}/market-overview")
    market_data = response.json()
    pretty_print_json(market_data, "Market Overview")

    print("\n" + "=" * 50)
    print("Demo completed successfully!")
    print("Interactive API Docs: http://localhost:8000/docs")

if __name__ == "__main__":
    demo_api()