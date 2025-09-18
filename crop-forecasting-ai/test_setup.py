#!/usr/bin/env python3
"""
Quick test script to verify the setup works
"""

import asyncio
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_imports():
    """Test that all imports work"""
    print("Testing imports...")
    
    try:
        # Test core imports
        from app.config import settings
        print("✓ Configuration imported successfully")
        
        from core.models.crop import CropType
        from core.models.market import MarketPrice
        from core.models.forecast import ForecastResult
        print("✓ Data models imported successfully")
        
        from ml.models.prophet_forecaster import ProphetForecaster
        print("✓ ML models imported successfully")
        
        from core.services.forecasting_service import forecasting_service
        print("✓ Services imported successfully")
        
        from app.api.routes import forecasting, crops, analytics
        print("✓ API routes imported successfully")
        
        return True
        
    except Exception as e:
        print(f"✗ Import failed: {e}")
        return False

async def test_database():
    """Test database initialization"""
    print("\nTesting database...")
    
    try:
        from data.storage.database import init_db, get_database_health
        
        # Initialize database
        await init_db()
        print("✓ Database initialized successfully")
        
        # Check health
        healthy = await get_database_health()
        if healthy:
            print("✓ Database health check passed")
        else:
            print("✗ Database health check failed")
            
        return healthy
        
    except Exception as e:
        print(f"✗ Database test failed: {e}")
        return False

async def test_models():
    """Test ML model loading"""
    print("\nTesting ML models...")
    
    try:
        from ml.inference.model_manager import get_model_manager
        
        model_manager = await get_model_manager()
        
        if model_manager.is_initialized:
            print("✓ Model manager initialized successfully")
            
            crops = model_manager.get_available_crops()
            print(f"✓ Found {len(crops)} available crop models")
            
            if crops:
                # Test forecasting
                crop_id = crops[0]["id"]
                forecast = await model_manager.get_forecast(crop_id, periods=7)
                
                if forecast:
                    print("✓ Forecast generation successful")
                    return True
                else:
                    print("✗ Forecast generation failed")
                    return False
            else:
                print("✗ No crop models available")
                return False
        else:
            print("✗ Model manager not initialized")
            return False
            
    except Exception as e:
        print(f"✗ Model test failed: {e}")
        return False

async def test_api_creation():
    """Test API application creation"""
    print("\nTesting API creation...")
    
    try:
        from app.main import app
        
        # Check if app was created
        if app:
            print("✓ FastAPI application created successfully")
            
            # Check routes
            routes = [route.path for route in app.routes]
            expected_routes = ["/api/v1/forecast", "/api/v1/crops", "/api/v1/analytics"]
            
            for expected in expected_routes:
                if any(expected in route for route in routes):
                    print(f"✓ Route {expected} found")
                else:
                    print(f"✗ Route {expected} not found")
                    
            return True
        else:
            print("✗ FastAPI application not created")
            return False
            
    except Exception as e:
        print(f"✗ API creation test failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("=" * 50)
    print("CROP FORECASTING AI - SETUP VERIFICATION")
    print("=" * 50)
    
    # Run tests
    tests = [
        ("Imports", test_imports()),
        ("Database", test_database()),
        ("ML Models", test_models()),
        ("API Creation", test_api_creation())
    ]
    
    results = []
    for test_name, test_coro in tests:
        print(f"\n--- {test_name} Test ---")
        result = await test_coro
        results.append((test_name, result))
    
    # Summary
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)
    
    passed = 0
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name:15} : {status}")
        if result:
            passed += 1
    
    print(f"\nTests passed: {passed}/{len(results)}")
    
    if passed == len(results):
        print("\n🎉 All tests passed! Your setup is ready.")
        print("\nTo start the application, run:")
        print("  python run.py")
        print("\nAPI docs will be available at:")
        print("  http://localhost:8000/api/v1/docs")
    else:
        print(f"\n❌ {len(results) - passed} tests failed. Please check the errors above.")
    
    return passed == len(results)

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)