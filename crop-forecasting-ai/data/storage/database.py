import asyncio
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Generator

from app.config import settings
from core.models.crop import Base as CropBase
from core.models.market import Base as MarketBase  
from core.models.forecast import Base as ForecastBase

logger = logging.getLogger(__name__)

# Create engines
if settings.DATABASE_URL.startswith("sqlite"):
    # SQLite configuration
    engine = create_engine(
        settings.DATABASE_URL,
        echo=settings.DATABASE_ECHO,
        connect_args={"check_same_thread": False}
    )
    async_engine = create_async_engine(
        settings.DATABASE_URL.replace("sqlite:///", "sqlite+aiosqlite:///"),
        echo=settings.DATABASE_ECHO
    )
else:
    # PostgreSQL configuration
    engine = create_engine(
        settings.DATABASE_URL,
        echo=settings.DATABASE_ECHO,
        pool_pre_ping=True,
        pool_recycle=300
    )
    async_engine = create_async_engine(
        settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"),
        echo=settings.DATABASE_ECHO,
        pool_pre_ping=True,
        pool_recycle=300
    )

# Session makers
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
AsyncSessionLocal = async_sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)

async def init_db() -> None:
    """Initialize database with all tables"""
    try:
        async with async_engine.begin() as conn:
            # Create all tables
            await conn.run_sync(CropBase.metadata.create_all)
            await conn.run_sync(MarketBase.metadata.create_all)
            await conn.run_sync(ForecastBase.metadata.create_all)
            
        logger.info("Database tables created successfully")
        
        # Insert initial data
        await populate_initial_data()
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

async def populate_initial_data() -> None:
    """Populate database with initial crop types and sample data"""
    from core.models.crop import CropType
    
    initial_crops = [
        {
            "name": "Wheat",
            "scientific_name": "Triticum aestivum",
            "category": "grains",
            "growing_season": "spring",
            "typical_yield_per_acre": 45.0,
            "water_requirements": "medium",
            "soil_type_preference": "well-drained loam",
            "days_to_maturity": 120
        },
        {
            "name": "Corn",
            "scientific_name": "Zea mays",
            "category": "grains",
            "growing_season": "summer",
            "typical_yield_per_acre": 180.0,
            "water_requirements": "high",
            "soil_type_preference": "fertile loam",
            "days_to_maturity": 100
        },
        {
            "name": "Tomato",
            "scientific_name": "Solanum lycopersicum",
            "category": "vegetables",
            "growing_season": "summer",
            "typical_yield_per_acre": 25.0,
            "water_requirements": "high",
            "soil_type_preference": "well-drained sandy loam",
            "days_to_maturity": 80
        },
        {
            "name": "Soybean",
            "scientific_name": "Glycine max",
            "category": "legumes",
            "growing_season": "summer",
            "typical_yield_per_acre": 50.0,
            "water_requirements": "medium",
            "soil_type_preference": "well-drained loam",
            "days_to_maturity": 115
        },
        {
            "name": "Potato",
            "scientific_name": "Solanum tuberosum",
            "category": "vegetables",
            "growing_season": "spring",
            "typical_yield_per_acre": 400.0,
            "water_requirements": "medium",
            "soil_type_preference": "loose, well-drained soil",
            "days_to_maturity": 90
        }
    ]
    
    try:
        async with AsyncSessionLocal() as session:
            # Check if crops already exist
            result = await session.execute(text("SELECT COUNT(*) FROM crop_types"))
            count = result.scalar()
            
            if count == 0:
                for crop_data in initial_crops:
                    crop = CropType(**crop_data)
                    session.add(crop)
                
                await session.commit()
                logger.info(f"Inserted {len(initial_crops)} initial crop types")
            else:
                logger.info("Initial crop data already exists, skipping...")
                
    except Exception as e:
        logger.error(f"Failed to populate initial data: {e}")
        raise

@asynccontextmanager
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Get async database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except SQLAlchemyError as e:
            await session.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            await session.close()

def get_sync_session() -> Generator[Session, None, None]:
    """Get synchronous database session"""
    session = SessionLocal()
    try:
        yield session
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        session.close()

async def get_database_health() -> bool:
    """Check database connectivity"""
    try:
        async with async_engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return False

# Dependency for FastAPI
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database session"""
    async with get_async_session() as session:
        yield session

class DatabaseManager:
    """Database management utilities"""
    
    @staticmethod
    async def create_backup() -> str:
        """Create database backup"""
        # Implement backup logic based on database type
        if settings.DATABASE_URL.startswith("sqlite"):
            import shutil
            from datetime import datetime
            
            db_path = settings.DATABASE_URL.replace("sqlite:///", "")
            backup_path = f"{db_path}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy2(db_path, backup_path)
            return backup_path
        else:
            # PostgreSQL backup logic
            raise NotImplementedError("PostgreSQL backup not implemented")
    
    @staticmethod
    async def restore_backup(backup_path: str) -> None:
        """Restore database from backup"""
        if settings.DATABASE_URL.startswith("sqlite"):
            import shutil
            db_path = settings.DATABASE_URL.replace("sqlite:///", "")
            shutil.copy2(backup_path, db_path)
        else:
            raise NotImplementedError("PostgreSQL restore not implemented")
    
    @staticmethod
    async def get_table_stats() -> dict:
        """Get database table statistics"""
        stats = {}
        async with get_async_session() as session:
            try:
                # Get row counts for each table
                tables = ["crop_types", "crop_production", "market_prices", 
                         "market_demand", "weather_data", "forecast_results"]
                
                for table in tables:
                    result = await session.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    stats[table] = result.scalar()
                    
            except Exception as e:
                logger.error(f"Failed to get table stats: {e}")
                
        return stats

if __name__ == "__main__":
    # Initialize database when run directly
    asyncio.run(init_db())