from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.services.config import settings
from loguru import logger
import certifi


client: AsyncIOMotorClient = None
database: AsyncIOMotorDatabase = None


async def connect_to_mongo():
    """Create database connection"""
    global client, database
    try:
        # Use certifi's CA bundle for proper SSL/TLS on Windows
        client = AsyncIOMotorClient(
            settings.MONGO_URL,
            serverSelectionTimeoutMS=30000,  # 30 seconds timeout
            connectTimeoutMS=30000,
            socketTimeoutMS=30000,
            tlsCAFile=certifi.where(),
            tlsAllowInvalidCertificates=True,
        )
        database = client[settings.DB_NAME]
        # Test connection
        await client.admin.command('ping')
        logger.info(f"✅ Connected to MongoDB: {settings.DB_NAME}")
    except Exception as e:
        logger.error(f"❌ Failed to connect to MongoDB: {str(e)}")
        raise


async def close_mongo_connection():
    """Close database connection"""
    global client
    if client:
        client.close()
        logger.info("✅ MongoDB connection closed")




def get_database() -> AsyncIOMotorDatabase:
    """Get database instance"""
    return database