import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

async def test_mongo():
    try:
        print("Testing MongoDB connection...")
        client = AsyncIOMotorClient('mongodb://mongodb:27017/oleve?replicaSet=rs0')
        await client.admin.command('ping')
        print("SUCCESS: MongoDB connection works!")
        await client.close()
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    asyncio.run(test_mongo())
