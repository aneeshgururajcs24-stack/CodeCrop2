#!/usr/bin/env python3
"""
Interactive, human-readable demo for the Crop Forecasting API
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def print_header(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def print_section(title):
    print(f"\n--- {title} ---")

def check_server():
    try:
        response = requests.get(f"{BASE_URL}/")
        return True
    except requests.exceptions.ConnectionError:
        print("❌ Server not running!")
        print("Please start the server first: python app.py")
        return False

def show_available_crops():
    print_section("Available Crops & Current Prices")

    response = requests.get(f"{BASE_URL}/available-crops")
    data = response.json()

    print(f"Currently tracking {data['total_crops']} crops:\n")

    for crop in data['supported_crops']:
        print(f"  {crop['name']:<10} | ${crop['current_price']:<8.2f} | Volatility: {crop['volatility']:<5.1f}% | Risk: {crop['risk_level'].title()}")

def show_crop_forecast():
    print_section("Crop Price Forecast")

    # Get user input
    print("\nSelect a crop to forecast:")
    print("1. Corn    2. Wheat    3. Soybean    4. Tomato    5. Potato")

    crops = ["corn", "wheat", "soybean", "tomato", "potato"]
    try:
        choice = int(input("Enter choice (1-5): ")) - 1
        if choice < 0 or choice >= len(crops):
            raise ValueError
        crop_name = crops[choice]
    except (ValueError, IndexError):
        crop_name = "corn"
        print("Invalid choice, defaulting to Corn")

    try:
        days = int(input("Forecast period (1-30 days, default 7): ") or "7")
        if days < 1 or days > 30:
            days = 7
    except ValueError:
        days = 7

    # Make API call
    forecast_request = {
        "crop_name": crop_name,
        "days": days,
        "region": "US"
    }

    response = requests.post(f"{BASE_URL}/forecast", json=forecast_request)
    data = response.json()

    insights = data['insights']
    forecast_data = data['forecast_data']

    print(f"\n{crop_name.title()} Forecast - Next {days} days")
    print("-" * 50)
    print(f"Current Price:     ${insights['current_price']}")
    print(f"Average Forecast:  ${insights['avg_forecast_price']}")
    print(f"Price Change:      {insights['price_change_pct']:+.1f}%")
    print(f"Trend:            {insights['trend'].title()}")
    print(f"Risk Level:       {insights['risk_level'].title()}")
    print(f"Recommendation:   {insights['recommendation']}")

    print(f"\nDaily Price Forecast (First 5 days):")
    print("Date       | Price   | Range")
    print("-" * 35)
    for day in forecast_data[:5]:
        print(f"{day['date']} | ${day['predicted_price']:<6.2f} | ${day['lower_bound']:.2f} - ${day['upper_bound']:.2f}")

    if len(forecast_data) > 5:
        print(f"... and {len(forecast_data) - 5} more days")

def show_crop_recommendations():
    print_section("Personalized Crop Recommendations")

    # Get user input
    print("\nTell us about your farm:")
    location = input("Location (e.g., Iowa): ") or "Iowa"

    try:
        farm_size = float(input("Farm size in acres: ") or "100")
    except ValueError:
        farm_size = 100.0

    print("\nBudget level:")
    print("1. Low    2. Medium    3. High")
    budget_choice = input("Choose (1-3): ") or "2"
    budget = {"1": "low", "2": "medium", "3": "high"}.get(budget_choice, "medium")

    print("\nRisk tolerance:")
    print("1. Low (Conservative)    2. Medium    3. High (Aggressive)")
    risk_choice = input("Choose (1-3): ") or "2"
    risk_tolerance = {"1": "low", "2": "medium", "3": "high"}.get(risk_choice, "medium")

    # Make API call
    recommendation_request = {
        "location": location,
        "farm_size_acres": farm_size,
        "budget": budget,
        "risk_tolerance": risk_tolerance
    }

    response = requests.post(f"{BASE_URL}/recommend-crops", json=recommendation_request)
    data = response.json()

    print(f"\nTop Recommendations for your {farm_size} acre farm in {location}")
    print("-" * 60)

    for i, rec in enumerate(data['recommendations'], 1):
        print(f"\n{i}. {rec['crop_name']} (Score: {rec['score']})")
        print(f"   Current Price:    ${rec['current_price']}")
        print(f"   Expected Change:  {rec['expected_price_change']:+.1f}%")
        print(f"   Risk Level:       {rec['risk_level'].title()}")
        print(f"   Est. Profit:      ${rec['estimated_profit_per_acre']}/acre")
        print(f"   Recommendation:   {rec['recommendation']}")

def show_market_overview():
    print_section("Market Overview")

    response = requests.get(f"{BASE_URL}/market-overview")
    data = response.json()

    print(f"Market Sentiment: {data['market_sentiment'].title()}")
    print(f"Crops Tracked: {data['total_crops_tracked']}")

    print(f"\nTop Performing Crops:")
    for i, performer in enumerate(data['top_performers'], 1):
        print(f"  {i}. {performer['crop']} ({performer['price_change']:+.1f}%) - {performer['risk']} risk")

    if data['market_alerts']:
        print(f"\nMarket Alerts:")
        for alert in data['market_alerts']:
            print(f"  - {alert}")

def interactive_menu():
    print_header("Crop Forecasting AI - Interactive Demo")

    if not check_server():
        return

    while True:
        print(f"\n{'='*40}")
        print("What would you like to do?")
        print("1. View Available Crops & Prices")
        print("2. Get Crop Price Forecast")
        print("3. Get Personalized Recommendations")
        print("4. View Market Overview")
        print("5. Exit")
        print("="*40)

        choice = input("Enter your choice (1-5): ").strip()

        try:
            if choice == "1":
                show_available_crops()
            elif choice == "2":
                show_crop_forecast()
            elif choice == "3":
                show_crop_recommendations()
            elif choice == "4":
                show_market_overview()
            elif choice == "5":
                print("\nThank you for using Crop Forecasting AI!")
                print("For more advanced features, visit: http://localhost:8000/docs")
                break
            else:
                print("Invalid choice. Please enter 1-5.")

        except Exception as e:
            print(f"Error: {e}")
            print("Please try again or check if the server is running.")

        input("\nPress Enter to continue...")

if __name__ == "__main__":
    interactive_menu()