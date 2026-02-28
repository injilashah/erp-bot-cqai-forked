import os
from dotenv import load_dotenv
from passlib.context import CryptContext
from fastapi.security import HTTPBearer

load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES =  1800
REFRESH_TOKEN_EXPIRE_DAYS = 7

MONGODB_URL = os.getenv("MONGODB_URL")
REDIS_URL = os.getenv("REDIS_URL")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
HF_TOKEN = os.getenv("HF_TOKEN")
HF_API_URL=os.getenv("HF_API_URL")

PINECONE_INDEX_NAME = "rag-docs-semantic-chunker"
PINECONE_DIMENSION = 1536
PINECONE_CLOUD = "aws"
PINECONE_REGION = "us-east-1"

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSION = 1536
SLM="Qwen/Qwen2.5-7B-Instruct:together"
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
RERANKER_THRESHOLD = float(0.3)
 
SMTP_SERVER=os.getenv("SMTP_SERVER")
SMTP_PORT=os.getenv("SMTP_PORT")
SMTP_USERNAME=os.getenv("SMTP_USERNAME")
SMTP_PASSWORD=os.getenv("SMTP_PASSWORD")

VALID_DEPARTMENTS = ["IT", "HR", "Facilities", "Branding and Marketing","Media and communications","COI", "Trainings", "Admin"]
RESEND_API_KEY=os.getenv("RESEND_API_KEY") 

BASE_URL=os.getenv("BASE_URL")
InviteSenderEmail =os.getenv("SenderEmail")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Rate limiting constants
LOGIN_RATE_LIMIT = 5  # Maximum 5 login attempts
LOGIN_WINDOW = 900  # 15 minutes window (900 seconds)
LOGIN_BLOCK_DURATION = 1800  # 30 minutes block after exceeding limit

# Global API rate limiting (all endpoints)
GLOBAL_RATE_LIMIT = 1000  # Maximum requests per window
GLOBAL_RATE_LIMIT_WINDOW = 60  # Window in seconds (e.g. 1000 req/min)
