#!/usr/bin/env python3
"""
Startup script for Crop Forecasting AI application
"""

import uvicorn
import asyncio
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def main():
    """Main entry point"""
    logger.info("Starting Crop Forecasting AI application...")
    
    # Ensure required directories exist
    Path("models").mkdir(exist_ok=True)
    Path("cache").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)
    
    # Run the application
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    main()