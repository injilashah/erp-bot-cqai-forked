from schemas import AccessControl,Department, Role  
from fastapi import Form,Request
from typing import List
from pydantic import EmailStr  
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
import os
from langchain_community.chat_message_histories import RedisChatMessageHistory
from config.settings import EMBEDDING_MODEL,EMBEDDING_DIMENSION,HF_TOKEN,SLM
from jose import jwt, JWTError, ExpiredSignatureError
from config.settings import (
    SECRET_KEY,
    ALGORITHM,
    LOGIN_BLOCK_DURATION,
    LOGIN_RATE_LIMIT,
    LOGIN_WINDOW,
    GLOBAL_RATE_LIMIT,
    GLOBAL_RATE_LIMIT_WINDOW,
)
from jose import jwt, JWTError, ExpiredSignatureError
from schemas import AuthenticationError,InternalServerError

def parse_access_control(
    departments: Department,
    min_access_level: Role,
    specific_users: List[EmailStr],
) -> AccessControl:
    dept_value = departments.value       
    role_value = int(min_access_level.value)   
    user_list = [str(u) for u in specific_users] if specific_users else None
    return AccessControl(
        departments=[dept_value],        
        min_access_level=role_value,     
        #is_public=is_public,
        specific_users=user_list
    )

def parse_emails(specific_users: str = Form(None)) -> List[str]:
    if not specific_users:
        return []
    emails = [email.strip() for email in specific_users.split(",")]
    return emails  

def init_embeddings(task_type:str):
    embeddings = OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        dimensions=EMBEDDING_DIMENSION,  # Match the Pinecone index dimension
        )
    return embeddings

def model_setup():
    model = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",   #or gemini-1.5-flash
        max_output_tokens=8192,
        top_p=1,
        timeout=30,
    )
    return model

def model_setup2() :  
        #print("########### CALLING SMALL LANGUaGE MODEL #############")
        llm = ChatOpenAI(
            base_url="https://router.huggingface.co/v1",
            api_key=HF_TOKEN,
            model=SLM,
            streaming=True
        )
        return llm 
          
def get_memory(session_id) -> object:
    """
    Retrieve conversational memory for a given session ID.

    Args:
        session_id (str): The session ID for which memory is requested.

    Returns:
        object: Conversational Memory object.
    """
    history = RedisChatMessageHistory(
        url=os.environ.get("REDIS_URL"), ttl=300, session_id=session_id)
    return history

async def clear_chat_cache(session_id: str):
    history = RedisChatMessageHistory(
            url=os.environ.get("REDIS_URL"),
            session_id=session_id
        )
    try:
        
        await history.aclear()
    except Exception as e:
        raise InternalServerError("Failed to clear cache")

def decode_jwt(token: str) -> str:
    try:
        payload = jwt.decode(
            token=token,
            key=SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        print("####### Payload from JWT:", payload)

        user_id = payload.get("user_id")
        return user_id

    except ExpiredSignatureError:
        raise AuthenticationError("Session expired")

    except JWTError:
        raise AuthenticationError("Session Invalid")

    
def init_doc_ingestion_system(request: Request):
    return request.app.state.ingestion_system

def get_reranker(request: Request):
    return request.app.state.reranker

def get_db(request: Request):
    return request.app.state.db

def build_page_link(request: Request, page: int, page_size: int):
    query_params = dict(request.query_params)
    query_params["page"] = page
    query_params["page_size"] = page_size

    return str(request.url.include_query_params(**query_params))

# Rate limiting using ratelimit library - simplified synchronous approach
from ratelimit import limits
from ratelimit.exception import RateLimitException
import time
from typing import Dict
import threading


# Storage for tracking blocked users and their block expiry
_blocked_users: Dict[str, float] = {}
_block_lock = threading.Lock()

# Create a rate-limited function using the decorator
@limits(calls=LOGIN_RATE_LIMIT, period=LOGIN_WINDOW)
def _check_rate_limit_calls(identifier: str):
    """
    Internal function that gets rate limited by the decorator.
    This function does nothing but serves as a counter for rate limiting.
    """
    return True

def check_login_rate_limit_ratelimit(identifier: str) -> bool:
    """
    Check if login attempt is allowed using ratelimit library.

    Args:
        identifier: IP address or email for rate limiting

    Returns:
        bool: True if allowed, False if rate limited
    """
    current_time = time.time()

    # Check if user is currently blocked (long-term block)
    with _block_lock:
        if identifier in _blocked_users:
            if current_time < _blocked_users[identifier]:
                return False  # Still blocked
            else:
                # Block expired, remove from blocked list
                del _blocked_users[identifier]

    try:
        # Try to call the rate-limited function
        _check_rate_limit_calls(identifier)
        return True  # Allowed

    except RateLimitException:
        # Rate limit exceeded, apply long-term block
        with _block_lock:
            _blocked_users[identifier] = current_time + LOGIN_BLOCK_DURATION
        return False  # Blocked

# Use ratelimit version as default
check_login_rate_limit = check_login_rate_limit_ratelimit


# Global rate limiting (shared across all endpoints)
GLOBAL_RATE_LIMIT_KEY = "global"


@limits(calls=GLOBAL_RATE_LIMIT, period=GLOBAL_RATE_LIMIT_WINDOW)
def _global_rate_limit_tick(key: str):
    """Internal no-op used as counter for global rate limiting."""
    return True


def check_global_rate_limit() -> bool:
    """
    Check if the global API rate limit allows another request.

    Returns:
        bool: True if allowed, False if rate limited.
    """
    try:
        _global_rate_limit_tick(GLOBAL_RATE_LIMIT_KEY)
        return True
    except RateLimitException:
        return False
