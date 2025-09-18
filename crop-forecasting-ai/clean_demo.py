#!/usr/bin/env python3
"""
Clean, human-readable demo output (no user interaction required)
"""

import requests

BASE_URL = "http://localhost:8000"

def print_header(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def check_server():
    try:
        requests.get(f"{BASE_URL}/")
        return True
    except:
        print("❌ Server not running! Start with: python app.py")
        return False

def show_clean_demo():
    print_header("Crop Forecasting AI - Clean Demo")

    if not check_server():
        return

    # 1. Available Crops
    print("\nAVAILABLE CROPS & CURRENT PRICES")
    print("-" * 50)

    response = requests.get(f"{BASE_URL}/available-crops")
    crops = response.json()['supported_crops']

    print(f"{'Crop':<12} {'Price':<10} {'Volatility':<12} {'Risk Level'}")
    print("-" * 50)
    for crop in crops:
        print(f"{crop['name']:<12} ${crop['current_price']:<9.2f} {crop['volatility']:<11.1f}% {crop['risk_level'].title()}")

    # 2. Sample Forecast - Corn
    print("\n\nSAMPLE FORECAST: CORN (7 DAYS)")
    print("-" * 50)

    response = requests.post(f"{BASE_URL}/forecast", json={
        "crop_name": "corn", "days": 7, "region": "US"
    })
    data = response.json()
    insights = data['insights']

    print(f"Current Price:      ${insights['current_price']}")
    print(f"Average Forecast:   ${insights['avg_forecast_price']}")
    print(f"Expected Change:    {insights['price_change_pct']:+.1f}%")
    print(f"Trend:             {insights['trend'].title()}")
    print(f"Risk Level:        {insights['risk_level'].title()}")
    print(f"Recommendation:    {insights['recommendation']}")

    print(f"\nDaily Forecasts:")
    print(f"{'Date':<12} {'Price':<8} {'Range'}")
    print("-" * 35)
    for day in data['forecast_data']:
        print(f"{day['date']} ${day['predicted_price']:<7.2f} ${day['lower_bound']:.2f}-${day['upper_bound']:.2f}")

    # 3. Sample Recommendations
    print("\n\nSAMPLE RECOMMENDATIONS: 100-ACRE FARM IN IOWA")
    print("-" * 60)

    response = requests.post(f"{BASE_URL}/recommend-crops", json={
        "location": "Iowa",
        "farm_size_acres": 100,
        "budget": "medium",
        "risk_tolerance": "medium"
    })
    recommendations = response.json()['recommendations']

    for i, rec in enumerate(recommendations, 1):
        print(f"\n{i}. {rec['crop_name']} (Score: {rec['score']})")
        print(f"   Current Price: ${rec['current_price']}")
        print(f"   Expected Change: {rec['expected_price_change']:+.1f}%")
        print(f"   Risk Level: {rec['risk_level'].title()}")
        print(f"   Est. Profit: ${rec['estimated_profit_per_acre']}/acre")
        print(f"   Advice: {rec['recommendation']}")

    # 4. Market Overview
    print("\n\nMARKET OVERVIEW")
    print("-" * 40)

    response = requests.get(f"{BASE_URL}/market-overview")
    market = response.json()

    print(f"Market Sentiment: {market['market_sentiment'].title()}")
    print(f"Crops Tracked: {market['total_crops_tracked']}")

    print(f"\nTop Performers:")
    for i, performer in enumerate(market['top_performers'], 1):
        print(f"  {i}. {performer['crop']} ({performer['price_change']:+.1f}%)")

    if market['market_alerts']:
        print(f"\nMarket Alerts:")
        for alert in market['market_alerts']:
            print(f"  - {alert}")

    print(f"\n\n{'='*60}")
    print("Demo completed!")
    print("For interactive features, run: python interactive_demo.py")
    print("For API docs, visit: http://localhost:8000/docs")
    print("="*60)

if __name__ == "__main__":
    show_clean_demo()