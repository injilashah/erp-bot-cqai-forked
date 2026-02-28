from fastapi.middleware.cors import CORSMiddleware
import sys
import os
from database.connection import DatabaseConnection
from source.backend_trs_module.services.db_services import DatabaseService
from source.backend_trs_module.services.email_service import EmailService
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import uvicorn
from contextlib import asynccontextmanager
from api import login_signup, qna, ticket_endpoints
from api.ticket_endpoints import set_services
import logfire
from schemas import APIException
from sentence_transformers import CrossEncoder
import torch
from source.backend_qna_rag_module.vector_db_ingestion import DocumentIngestionSystem
logfire.configure(environment="development")

@asynccontextmanager
async def lifespan(app: FastAPI):
    
    """Initialize database and email services on startup"""
    logfire.info("Application startup: initializing core components")
    try:
        logfire.info("Initializing DocumentIngestionSystem...")
        app.state.ingestion_system = DocumentIngestionSystem()
        logfire.info("Initializing MongoDB connection...")
        app.state.db_conn = DatabaseConnection()
        app.state.db = await app.state.db_conn.connect_to_mongo()
        logfire.info("MongoDB connected successfully")

        logfire.info("Initializing DB and Email services...")
        global db_service, email_service
        db_service = DatabaseService(app.state.db)
        email_service = EmailService()
        set_services(email_service, db_service)
        logfire.info("Initializing reranker model...")
        app.state.reranker = CrossEncoder(
            "cross-encoder/ms-marco-MiniLM-L-6-v2",
            num_labels=1,
            max_length=512,
            activation_fn=torch.nn.Sigmoid()
        )
        logfire.info("CrossEncoder reranker initialized")
        
      
    except Exception as e:
        logfire.error("Startup failure: Component initialization failed", error=str(e))
        raise e
    
    yield

    try:
        if hasattr(app.state, "db_conn"):
            await app.state.db_conn.close_mongo_connection()
            logfire.info("MongoDB connection closed")

    except Exception as  e:
        logfire.error("Error during cleanup", error=str(e))
        
app = FastAPI(
    title="ERP Bot ",
    description="Combined TRS and QnA RAG API",
    version="1.0.0",
    lifespan=lifespan,
    
)
logfire.instrument_fastapi(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi import Request 
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse



@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    errors: dict[str, list[str]] = {}

    for err in exc.errors():
        loc = err.get("loc", [])
        error_type = err.get("type", "")
        error_msg = err.get("msg", "").lower()

        field = next(
            (str(x) for x in reversed(loc) if isinstance(x, str)),
            "body",
        )

        if error_type == "missing":
            message = "This field is required"

        elif error_type == "extra_forbidden":
            message = "This field is not allowed"

        elif "email" in error_type:
            message = "Please enter a valid email address"

        elif "url" in error_type:
            message = "Please enter a valid URL"

        elif "datetime" in error_type:
            message = "Please enter a valid date/time"
        

        elif error_type == "string_too_short":
            min_len = err.get("ctx", {}).get("min_length")
            message = f"This field is too short. Minimum length should be {min_len} characters"

        elif error_type == "string_too_long":
            max_len = err.get("ctx", {}).get("max_length")
            message = f"This field is too long. Maximum length should be {max_len} characters"


        elif "greater_than_equal" in error_type:
            ge = err.get("ctx", {}).get("ge")
            message = f"Value must be greater than or equal to {ge}"

        elif "less_than_equal" in error_type:
            le = err.get("ctx", {}).get("le")
            message = f"Value must be less than or equal to {le}"

        elif "enum" in error_type:
            message = "Invalid value selected"

        elif "type_error" in error_type:
            message = "Invalid data type"

        else:
            message = "Invalid input"

        if message not in errors.setdefault(field, []):
            errors[field].append(message)

    logfire.warning(
        "Request validation failed",
        path=request.url.path,
        errors=errors,
    )

    return JSONResponse(
        status_code=422,
        content={
            "error": "VALIDATION_ERROR",
            "message": errors,
        },
    )

@app.exception_handler(APIException)
async def api_exception_handler(request: Request, exc: APIException):
    """Handle custom API exceptions"""
    logfire.error(f"API Exception: {exc.error_code} - {exc.message}", exc_info=True)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "message": exc.message
        }
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle FastAPI HTTPExceptions with consistent JSON format"""
    error_code_map = {
        422: "VALIDATION_ERROR",
        401: "AUTHENTICATION_ERROR",
        403: "AUTHORIZATION_ERROR",
        404: "NOT_FOUND",
        409: "CONFLICT",
        500: "INTERNAL_SERVER_ERROR",
        503: "SERVICE_UNAVAILABLE"
    }

    error_code = error_code_map.get(exc.status_code, "HTTP_ERROR")
    logfire.error(f"HTTP Exception: {exc.status_code} - {exc.detail}", exc_info=True)

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": error_code,
            "message": exc.detail or "An error occurred"
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle any unhandled exceptions"""
    logfire.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred"
        }
    )

app.include_router(login_signup.authenticated_router, tags=["Authentication Required"])
app.include_router(login_signup.public_router, tags=["Public Endpoints"])
app.include_router(qna.http_router,tags=["Authentication Required"])
app.include_router(qna.ws_router,tags=["Authentication Required"])
app.include_router(ticket_endpoints.router,tags=["Authentication Required"])

@app.get("/")
async def root():
    return {
        "message": "Welcome to ERP Bot",
        "docs": "/docs"
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8001,reload=True)






