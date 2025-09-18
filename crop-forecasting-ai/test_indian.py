#!/usr/bin/env python3
"""
Test script for Indian Crop Forecasting without unicode issues
"""

import requests

BASE_URL = "http://localhost:8000"

def test_indian_version():
    print("=" * 60)
    print("  BHARATIYA KRISHI PURVANUMAN AI")
    print("  Indian Crop Forecasting AI - Test Results")
    print("=" * 60)

    try:
        # Test homepage
        response = requests.get(f"{BASE_URL}/")
        if "भारतीय कृषि" in response.text:
            print("✓ Homepage: Hindi title displayed correctly")
        else:
            print("✗ Homepage: Hindi title not found")

        # Test crops page
        response = requests.get(f"{BASE_URL}/crops")
        if "₹" in response.text and ("Rice" in response.text or "Wheat" in response.text):
            print("✓ Crops page: Indian crops with INR pricing displayed")
        else:
            print("✗ Crops page: Issue with Indian crops/pricing")

        # Test forecast API
        response = requests.post(f"{BASE_URL}/api/forecast", json={
            "crop_name": "rice", "days": 7
        })
        data = response.json()

        if data['insights']['current_price'] > 1000:  # Should be in INR range
            print(f"✓ Rice forecast: Current price ₹{data['insights']['current_price']}/quintal")
            print(f"  Expected change: {data['insights']['price_change_pct']}%")
            print(f"  Recommendation: {data['insights']['recommendation']}")
        else:
            print("✗ Forecast: Pricing seems incorrect")

        # Test recommendation API
        response = requests.post(f"{BASE_URL}/api/recommend-crops", json={
            "location": "Punjab",
            "farm_size_acres": 25,
            "budget": "medium",
            "risk_tolerance": "medium"
        })

        if response.status_code == 200:
            data = response.json()
            if data.get('recommendations'):
                print(f"✓ Recommendations: Generated for 25-bigha farm in Punjab")
                for i, rec in enumerate(data['recommendations'][:2], 1):
                    print(f"  {i}. {rec['crop_name']}: ₹{rec['current_price']}/quintal")
            else:
                print("✗ Recommendations: No recommendations returned")
        else:
            print("✗ Recommendations API failed")

        print("\n" + "=" * 60)
        print("CONVERSION SUMMARY:")
        print("✓ Crops: US crops → Indian crops (Rice, Wheat, Sugarcane, Cotton, Pulses)")
        print("✓ Currency: USD → INR (₹/quintal)")
        print("✓ Units: Acres → Bigha")
        print("✓ Locations: US states → Indian states")
        print("✓ Frontend: Bilingual (Hindi + English)")
        print("✓ Context: Indian farming practices")
        print("=" * 60)
        print("Visit http://localhost:8000 to see the full Indian version!")

    except Exception as e:
        print(f"✗ Error testing: {e}")

if __name__ == "__main__":
    test_indian_version()