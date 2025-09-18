import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
import httpx
import pandas as pd
from pydantic import BaseModel

from app.config import settings

logger = logging.getLogger(__name__)

class USDADataCollector:
    """USDA NASS API data collector for crop production and price data"""
    
    BASE_URL = "https://quickstats.nass.usda.gov/api"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.USDA_API_KEY
        self.session = None
        
    async def __aenter__(self):
        self.session = httpx.AsyncClient(timeout=settings.API_TIMEOUT_SECONDS)
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.aclose()
    
    async def get_crop_production_data(
        self,
        crop_name: str,
        state: Optional[str] = None,
        year: Optional[int] = None,
        start_year: Optional[int] = None,
        end_year: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch crop production data from USDA NASS
        
        Args:
            crop_name: Name of the crop (e.g., "CORN", "WHEAT", "SOYBEANS")
            state: State name (optional, if None gets national data)
            year: Specific year (optional)
            start_year: Start year for range query
            end_year: End year for range query
        """
        if not self.api_key:
            logger.warning("USDA API key not configured, returning sample data")
            return await self._get_sample_production_data(crop_name, state, year)
        
        params = {
            "key": self.api_key,
            "source_desc": "SURVEY",
            "sector_desc": "CROPS",
            "commodity_desc": crop_name.upper(),
            "statisticcat_desc": "PRODUCTION",
            "format": "JSON"
        }
        
        if state:
            params["state_name"] = state.upper()
        
        if year:
            params["year"] = str(year)
        elif start_year and end_year:
            params["year__GE"] = str(start_year)
            params["year__LE"] = str(end_year)
        
        try:
            response = await self.session.get(f"{self.BASE_URL}/api_GET", params=params)
            response.raise_for_status()
            
            data = response.json()
            if "data" in data:
                return self._process_production_data(data["data"])
            else:
                logger.warning(f"No production data found for {crop_name}")
                return []
                
        except Exception as e:
            logger.error(f"Error fetching USDA production data: {e}")
            return await self._get_sample_production_data(crop_name, state, year)
    
    async def get_crop_price_data(
        self,
        crop_name: str,
        state: Optional[str] = None,
        year: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Fetch crop price data from USDA NASS"""
        if not self.api_key:
            logger.warning("USDA API key not configured, returning sample data")
            return await self._get_sample_price_data(crop_name, state, year)
        
        params = {
            "key": self.api_key,
            "source_desc": "SURVEY",
            "sector_desc": "CROPS",
            "commodity_desc": crop_name.upper(),
            "statisticcat_desc": "PRICE RECEIVED",
            "format": "JSON"
        }
        
        if state:
            params["state_name"] = state.upper()
        if year:
            params["year"] = str(year)
        
        try:
            response = await self.session.get(f"{self.BASE_URL}/api_GET", params=params)
            response.raise_for_status()
            
            data = response.json()
            if "data" in data:
                return self._process_price_data(data["data"])
            else:
                return []
                
        except Exception as e:
            logger.error(f"Error fetching USDA price data: {e}")
            return await self._get_sample_price_data(crop_name, state, year)
    
    async def get_available_crops(self) -> List[str]:
        """Get list of available crops from USDA"""
        if not self.api_key:
            return ["CORN", "WHEAT", "SOYBEANS", "COTTON", "RICE"]
        
        params = {
            "key": self.api_key,
            "param": "commodity_desc",
            "format": "JSON"
        }
        
        try:
            response = await self.session.get(f"{self.BASE_URL}/get_param_values", params=params)
            response.raise_for_status()
            
            data = response.json()
            if "commodity_desc" in data:
                return [crop for crop in data["commodity_desc"] if crop]
            return []
            
        except Exception as e:
            logger.error(f"Error fetching available crops: {e}")
            return ["CORN", "WHEAT", "SOYBEANS", "COTTON", "RICE"]
    
    def _process_production_data(self, raw_data: List[Dict]) -> List[Dict[str, Any]]:
        """Process raw USDA production data"""
        processed = []
        
        for record in raw_data:
            try:
                processed_record = {
                    "crop_name": record.get("commodity_desc", "").title(),
                    "state": record.get("state_name", ""),
                    "county": record.get("county_name"),
                    "year": int(record.get("year", 0)),
                    "value": self._parse_numeric_value(record.get("Value")),
                    "unit": record.get("unit_desc", ""),
                    "data_item": record.get("short_desc", ""),
                    "source": "USDA_NASS"
                }
                
                if processed_record["value"] is not None:
                    processed.append(processed_record)
                    
            except (ValueError, TypeError) as e:
                logger.warning(f"Skipping invalid record: {e}")
                continue
        
        return processed
    
    def _process_price_data(self, raw_data: List[Dict]) -> List[Dict[str, Any]]:
        """Process raw USDA price data"""
        processed = []
        
        for record in raw_data:
            try:
                processed_record = {
                    "crop_name": record.get("commodity_desc", "").title(),
                    "state": record.get("state_name", ""),
                    "year": int(record.get("year", 0)),
                    "month": self._parse_month(record.get("reference_period_desc")),
                    "price": self._parse_numeric_value(record.get("Value")),
                    "unit": record.get("unit_desc", ""),
                    "source": "USDA_NASS"
                }
                
                if processed_record["price"] is not None:
                    processed.append(processed_record)
                    
            except (ValueError, TypeError) as e:
                logger.warning(f"Skipping invalid price record: {e}")
                continue
        
        return processed
    
    def _parse_numeric_value(self, value_str: str) -> Optional[float]:
        """Parse numeric value from USDA string format"""
        if not value_str or value_str.strip() in ["(D)", "(Z)", "(NA)", ""]:
            return None
        
        # Remove commas and convert to float
        try:
            clean_value = value_str.replace(",", "").strip()
            return float(clean_value)
        except ValueError:
            return None
    
    def _parse_month(self, period_str: str) -> Optional[int]:
        """Parse month from period description"""
        if not period_str:
            return None
        
        month_map = {
            "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4,
            "MAY": 5, "JUN": 6, "JUL": 7, "AUG": 8,
            "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12
        }
        
        for month_abbr, month_num in month_map.items():
            if month_abbr in period_str.upper():
                return month_num
        
        return None
    
    async def _get_sample_production_data(
        self, crop_name: str, state: Optional[str], year: Optional[int]
    ) -> List[Dict[str, Any]]:
        """Generate sample production data when API is not available"""
        import random
        
        current_year = datetime.now().year
        years = [year] if year else list(range(current_year - 5, current_year))
        states = [state] if state else ["Iowa", "Illinois", "Nebraska", "Kansas"]
        
        sample_data = []
        
        for y in years:
            for s in states:
                # Generate realistic production values based on crop type
                base_values = {
                    "CORN": random.uniform(150, 200),
                    "WHEAT": random.uniform(40, 60),
                    "SOYBEANS": random.uniform(45, 65),
                    "COTTON": random.uniform(800, 1200),
                    "RICE": random.uniform(6000, 8000)
                }
                
                base_value = base_values.get(crop_name.upper(), 50)
                production = base_value * random.uniform(0.8, 1.2)
                
                sample_data.append({
                    "crop_name": crop_name.title(),
                    "state": s,
                    "county": f"{s} County",
                    "year": y,
                    "value": round(production, 2),
                    "unit": "BU / ACRE" if crop_name.upper() in ["CORN", "WHEAT", "SOYBEANS"] else "LB / ACRE",
                    "data_item": f"{crop_name.upper()}, GRAIN - YIELD, MEASURED IN BU / ACRE",
                    "source": "SAMPLE_DATA"
                })
        
        return sample_data
    
    async def _get_sample_price_data(
        self, crop_name: str, state: Optional[str], year: Optional[int]
    ) -> List[Dict[str, Any]]:
        """Generate sample price data when API is not available"""
        import random
        
        current_year = datetime.now().year
        years = [year] if year else list(range(current_year - 3, current_year + 1))
        states = [state] if state else ["Iowa", "Illinois", "Nebraska"]
        
        sample_data = []
        
        for y in years:
            for month in range(1, 13):
                for s in states:
                    # Generate realistic price ranges
                    base_prices = {
                        "CORN": random.uniform(4.0, 6.5),
                        "WHEAT": random.uniform(5.5, 8.0),
                        "SOYBEANS": random.uniform(12.0, 16.0),
                        "COTTON": random.uniform(0.65, 0.85),
                        "RICE": random.uniform(12.0, 18.0)
                    }
                    
                    base_price = base_prices.get(crop_name.upper(), 5.0)
                    # Add seasonal variation
                    seasonal_factor = 1 + 0.1 * np.sin(2 * np.pi * month / 12)
                    price = base_price * seasonal_factor * random.uniform(0.9, 1.1)
                    
                    sample_data.append({
                        "crop_name": crop_name.title(),
                        "state": s,
                        "year": y,
                        "month": month,
                        "price": round(price, 2),
                        "unit": "$ / BU" if crop_name.upper() in ["CORN", "WHEAT", "SOYBEANS"] else "$ / LB",
                        "source": "SAMPLE_DATA"
                    })
        
        return sample_data

# Utility function for batch data collection
async def collect_historical_data(
    crops: List[str],
    states: List[str],
    start_year: int = 2020,
    end_year: Optional[int] = None
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Collect historical data for multiple crops and states
    
    Args:
        crops: List of crop names
        states: List of state names
        start_year: Start year for data collection
        end_year: End year (defaults to current year)
    
    Returns:
        Dictionary with crop names as keys and data lists as values
    """
    if end_year is None:
        end_year = datetime.now().year
    
    all_data = {}
    
    async with USDADataCollector() as collector:
        for crop in crops:
            logger.info(f"Collecting data for {crop}")
            crop_data = []
            
            for state in states:
                try:
                    # Get production data
                    production_data = await collector.get_crop_production_data(
                        crop, state, start_year=start_year, end_year=end_year
                    )
                    crop_data.extend(production_data)
                    
                    # Get price data
                    price_data = await collector.get_crop_price_data(
                        crop, state, year=end_year
                    )
                    crop_data.extend(price_data)
                    
                    # Add small delay to respect API limits
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    logger.error(f"Error collecting data for {crop} in {state}: {e}")
                    continue
            
            all_data[crop] = crop_data
            logger.info(f"Collected {len(crop_data)} records for {crop}")
    
    return all_data

if __name__ == "__main__":
    # Test the collector
    import numpy as np
    
    async def test_collector():
        async with USDADataCollector() as collector:
            crops = await collector.get_available_crops()
            print(f"Available crops: {crops[:10]}")
            
            # Test production data
            corn_data = await collector.get_crop_production_data("CORN", "Iowa", 2023)
            print(f"Corn production data: {len(corn_data)} records")
            
            # Test price data
            price_data = await collector.get_crop_price_data("CORN", "Iowa", 2023)
            print(f"Corn price data: {len(price_data)} records")
    
    asyncio.run(test_collector())