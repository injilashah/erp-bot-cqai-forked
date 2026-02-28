import motor.motor_asyncio
from pinecone import Pinecone, ServerlessSpec
from config.settings import MONGODB_URL, PINECONE_API_KEY, PINECONE_REGION, PINECONE_CLOUD, PINECONE_INDEX_NAME, PINECONE_DIMENSION
from schemas import ValidationError, ServiceUnavailableError, InternalServerError
import motor.motor_asyncio

class DatabaseConnection:
    """Establishes and checks connection to MongoDB"""

    def __init__(self):
        self.db_client = None
        self.database = None

    async def connect_to_mongo(self):
        """
        Connect to MongoDB and verify connection with a ping.
        Raises:
            ValidationError: if MONGODB_URL is not set.
            ServiceUnavailableError: if connection fails or ping fails.
        """
        try:
            mongodb_url = MONGODB_URL
            if not mongodb_url or mongodb_url.strip() == "":
                raise ValidationError("MONGODB_URL is not set. Please define it in your .env file.")

            print(f"Connecting to MongoDB at: {mongodb_url}")
            self.db_client = motor.motor_asyncio.AsyncIOMotorClient(mongodb_url)
            self.database = self.db_client.get_database()

            ping_result = await self.database.command("ping")
            if ping_result.get("ok") != 1:
                raise ServiceUnavailableError(f"MongoDB ping failed. Result: {ping_result}")

            return self.database

        except Exception as e:
            print(f"Failed to connect to MongoDB: {e}")
            raise InternalServerError(f"Unexpected error connecting to MongoDB: {str(e)}")

    async def close_mongo_connection(self):
        """Close the MongoDB connection safely."""
        self.db_client.close()
                
        
def init_pinecone_index(index_name=None):
    pc = Pinecone(api_key=PINECONE_API_KEY)
    existing = [idx["name"] for idx in pc.list_indexes()]
    if index_name is None:
        index_name = PINECONE_INDEX_NAME
    if index_name not in existing:
        """pc.create_index(
            name=index_name,
            dimension=768,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1")
        )"""
        pc.create_index(
            name=index_name,
            vector_type="dense",
            dimension=PINECONE_DIMENSION,   
            metric="dotproduct",
            spec=ServerlessSpec(cloud=PINECONE_CLOUD, region=PINECONE_REGION)
        )
    index = pc.Index(index_name)
    return index
    