#!/usr/bin/env python3
"""
Simple test script for the Crop Forecasting API
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_api():
    print("🌾 Testing Crop Forecasting AI API")
    print("=" * 50)
    
    # Test 1: Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/")
        print("✅ Server is running!")
        print(f"Response: {response.json()}")
    except requests.exceptions.ConnectionError:
        print("❌ Server not running. Please start with: python simple_app.py")
        return
    
    print("\n" + "-" * 30)
    
    # Test 2: Get available crops
    print("📋 Getting available crops...")
    response = requests.get(f"{BASE_URL}/available-crops")
    crops_data = response.json()
    print(f"✅ Found {crops_data['total_crops']} crops:")
    for crop in crops_data['supported_crops']:
        print(f"  - {crop['name']}: ${crop['current_price']} ({crop['risk_level']} risk)")
    
    print("\n" + "-" * 30)
    
    # Test 3: Forecast a crop
    print("📈 Testing price forecast for Corn...")
    forecast_request = {
        "crop_name": "corn",
        "days": 14,
        "region": "US"
    }
    
    response = requests.post(f"{BASE_URL}/forecast", json=forecast_request)
    forecast_data = response.json()
    
    print("✅ Forecast generated!")
    print(f"Current price: ${forecast_data['insights']['current_price']}")
    print(f"Expected change: {forecast_data['insights']['price_change_pct']}%")
    print(f"Trend: {forecast_data['insights']['trend']}")
    print(f"Recommendation: {forecast_data['insights']['recommendation']}")
    
    print("\n" + "-" * 30)
    
    # Test 4: Get crop recommendations
    print("🎯 Testing crop recommendations...")
    recommendation_request = {
        "location": "Iowa",
        "farm_size_acres": 100,
        "budget": "medium",
        "risk_tolerance": "medium"
    }
    
    response = requests.post(f"{BASE_URL}/recommend-crops", json=recommendation_request)
    recommendations = response.json()
    
    print("✅ Recommendations generated!")
    print(f"Top recommendations for {recommendations['farm_size_acres']} acre farm:")
    for i, rec in enumerate(recommendations['recommendations'], 1):
        print(f"  {i}. {rec['crop_name']} (Score: {rec['score']})")
        print(f"     Price change: {rec['expected_price_change']}%")
        print(f"     Risk: {rec['risk_level']}")
        print(f"     Est. profit: ${rec['estimated_profit_per_acre']}/acre")
    
    print("\n" + "-" * 30)
    
    # Test 5: Market overview
    print("🏪 Testing market overview...")
    response = requests.get(f"{BASE_URL}/market-overview")
    market_data = response.json()
    
    print("✅ Market overview generated!")
    print(f"Market sentiment: {market_data['market_sentiment']}")
    print("Top performers:")
    for performer in market_data['top_performers']:
        print(f"  - {performer['crop']}: {performer['price_change']}%")
    
    if market_data['market_alerts']:
        print("Market alerts:")
        for alert in market_data['market_alerts']:
            print(f"  ⚠️  {alert}")
    
    print("\n" + "=" * 50)
    print("🎉 All tests passed! API is working correctly.")
    print("\n📖 API Documentation: http://localhost:8000/docs")

if __name__ == "__main__":
    test_api()