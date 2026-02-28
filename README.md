
# ERP-BOT

- Erp Bot is an AI-powered internal assistant designed to enhance employee productivity and streamline organizational workflows. It serves as a single conversational interface that answers FAQs, automates HR and IT processes, retrieves information securely, and raises tickets across departments.
- The assistant supports employees with real-time, role-based information access, eliminating the need to navigate multiple portals or systems.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Installation](#installation)
- [Configuration](#configuration)
- [Project Structure](#project-structure)
- [API Documentation](#api-documentation)
- [Additional Resources](#additional-resources)


## Overview

The system is structured around two core modules:

- **QnA RAG Module**: Document-based question answering with access control, query rewriting, and real-time streaming responses
- **TRS (Ticket Raising System)**: Analyzes employee queries, routes tickets to appropriate departments, and manages the complete ticket lifecycle

## Features

### QnA

- **Document Ingestion**: Upload PDFs, TXT files with fine-grained access control
- **Access Control**: Department and  role based access control
- **Query Rewriting**: Uses conversation history for better vecctor search with context
- **Vector Search**: Pinecone powered semantic similarity search with cross encoder reranking
- **Streaming Responses**: Real time answer generation via WebSocket 
- **Conversation Memory**: Maintains cache with Redis.

### TRS

- **Smart Routing**: Vector search based automatic ticket routing to different departments.
- **Email Integration**: Automated email notifications for ticket creation and responses
- **Status Management**: Ticket lifecycle tracking (To_do, In-Progress, Resolved, Rejected)
- **Conversation Storage**: Full chat history saved in MongoDB for auditability.
- **Handler Interface**: Department handlers can view and respond to assigned tickets


## Installation

### Prerequisites

- Python 3.12.2 (stable version)
- MongoDB instance (local or Atlas)
- Pinecone account and API key
- OpenAI API key (for embeddings and evaluation ) (could also use other free API keys)
- Hugging Face token (for SLM models)
- Redis instance (for maintaining cache)
- SMTP credentials for email notifications (Gmail or other)
- Pydantic Logfire token (optional, for observability)


### Step 1: Clone Repository

```bash
git clone <repository-url>
cd erp-bot
```

### Step 2: Create Virtual Environment

**macOS/Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**

```bash
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

```bash
#Or Install from setup.py
pip install -e . 
```

### Step 4: Environment Configuration

Create a `.env` file in the project root:

```bash
cp .env.example .env  # If example exists, otherwise create manually
```

See [Configuration](#configuration) section for required environment variables.

### Step 5: Run the Application

```bash
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```
The application will be accessible at `http://localhost:8001`. Interactive API documentation (Swagger UI) can be found at `http://localhost:8001/docs`.


## Configuration

### Environment Variables

Create a `.env` file with the following configuration:

```env
MONGODB_URL=mongodb+srv://username:password@cluster.mongodb.net/database_name?retryWrites=true&w=majority
PINECONE_API_KEY=your-pinecone-api-key-here
PINECONE_INDEX_NAME=rag-docs-semantic-chunker
OPENAI_API_KEY=your-openai-api-key-here
GOOGLE_API_KEY=your-google-api-key-here
HF_TOKEN=your-huggingface-token-here
REDIS_URL=redis://localhost:6379
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@example.com
SMTP_PASSWORD=your-app-password-here
HR_EMAIL=hr-team@company.com
IT_EMAIL=it-support@company.com
FACILITIES_EMAIL=facilities@company.com
ADMIN_EMAIL=admin@company.com
COI_EMAIL=coi@company.com
TRAININGS_EMAIL=trainings@company.com
RERANKER_THRESHOLD=0.3
LOGFIRE_TOKEN=your-logfire-token-here
```

## Project Structure

```
erp-bot/
├── api/                             # API Routers for different functionalities
│   ├── login_signup.py              # User authentication and registration
│   ├── qna.py                       # QnA RAG endpoints 
│   └── ticket_endpoints.py          # Ticket raising and management endpoints
├── auth/                            # Authentication and Authorization logic
│   ├── authentication.py
│   └── authorization.py
├── config/                          # Configuration settings
│   └── settings.py
├── database/                        # Database connection and utilities
│   └── connection.py
├── source/                          # Core business logic modules
│   ├── backend_qna_rag_module/      # QnA RAG Module components
│   │   ├── retriever.py             # Retreives docs from pinecone and generates response
|   |   ├── rewrite_query.py         # analyzes the chat history and rewrites the query 
│   │   └── vector_db_ingestion.py   # Document ingestion for vector DB
│   └── backend_trs_module/          # Ticket Raising System Module components
│       ├── services/                # Services related to TRS
│       │   ├── db_services.py       # Database service for tickets
│       │   └── email_service.py     # Email notification service
│       └── vector_search_for_routing/ # Logic for routing tickets
│           ├── data-ingestion.py
│           ├── preprocess.py
│           └── retrieve.py
├── main.py                          # Main FastAPI application entry point
├── schemas.py                       # Pydantic models and custom exceptions
├── requirements.txt                 # Python dependencies
├── LICENSE                          # Project license
├── setup.py                         # Project setup script
├── utils.py                         # Utility functions
├── test/                            # Unit and integration tests
└── README.md                        # This README file
```

## API Documentation

The ERP Bot provides a unified FastAPI application that integrates both QnA RAG and TRS functionalities. Detailed interactive API documentation (Swagger UI) is available at `/docs` when the application is running.

### Authentication & Authorization

-   `POST /api/admin/create_invite` - Admin creates an invitation for a new user.
-   `POST /api/registe_with_invite` - Register a new user.
-   `POST /api/login` - Authenticate user and receive JWT token.
-   `POST /api/logout` - Logouts user.
-   `GET /api/admin/get_all_employees` - Admin retrieves all registered users.
-   `POST /api/admin/change_employee_authorization` - Admin modifies user roles/access.
-   `GET /api/admin/get_employee_details_by_id` - Returns info about a specific employee.


### Qna Endpoints

-   `POST /api/qna/ingest_document` - Upload and ingest documents with access control.
-   `POST /ask` - Ask questions to the RAG system (non-streaming).
-   `WebSocket /ws/ask_question_with_streaming` - Real time streaming.
-   `GET /api/qna/index-stats` - Get Pinecone index statistics.
-   `GET /api/qna/get_available_departments_and_roles` - Returns list of departments and access levels.
-   `POST /clear_cache` - Clears redis cache for a particular user.


### TRS Endpoints

-   `POST /api/raise_ticket` - Submit a support ticket/query.
-   `GET /api/get_tickets_raised_by_user` - Retrieve tickets raised by the authenticated user.
-   `GET /api/get_tickets_assigned_to_handler` - Handler endpoint to view assigned tickets.
-   `GET /api/get_ticket_details_by_ticket_id` - Get detailed information about a specific ticket.
-   `POST /api/respond_to_ticket` - Handler endpoint to respond to tickets.


## Additional Resources

### Documentation

- [LangChain Documentation](https://python.langchain.com/docs/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [MongoDB Motor Documentation](https://motor.readthedocs.io/)
- [Pinecone Documentation](https://docs.pinecone.io/)
- [Pydantic Logfire Documentation](https://logfire.pydantic.dev/docs/)

# To generate jwt key run:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Authors

- **CQAI COI (Centre of Innovation) Team** - *Initial work*
