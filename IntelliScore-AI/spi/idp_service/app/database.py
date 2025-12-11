import os
import motor.motor_asyncio
from datetime import datetime

# 1. Connection String
# Use "localhost" since you are running this outside of Docker (uvicorn locally)
MONGO_URL = os.getenv("MONGO_URL", "mongodb://admin:password@localhost:27017")

# 2. Initialize Client
client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URL)
db = client.spi_db
collection = db.documents

async def save_document(filename, doc_type, extracted_data):
    """
    Saves document metadata and extraction results to MongoDB.
    """
    record = {
        "filename": filename,
        "upload_timestamp": datetime.now(),
        "detected_type": doc_type,
        "extraction_status": "success",
        "data": extracted_data
    }

    # Insert into DB
    result = await collection.insert_one(record)
    return str(result.inserted_id)