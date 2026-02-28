# ERP-Bot - API Documentation

## Overview

The router files within this FastAPI service provide comprehensive endpoints for user authentication, document management, Q&A retrieval, and support ticket handling. The system consists of three main router modules:

1. **login_signup.py**: Handles user authentication, registration, and authorization management. Implements an invite-based registration system and admin-level user management capabilities.

2. **qna.py**: Manages document ingestion into the knowledge base and provides RAG (Retrieval-Augmented Generation) question-answering capabilities with both REST and WebSocket interfaces.

3. **ticket_endpoints.py**: Handles support ticket lifecycle management including ticket creation, retrieval, and handler responses with automated email notifications.

## Files Description

### 1. login_signup.py

- **Purpose:** Manages user authentication, invite-based registration, and authorization controls.
- **Endpoints:**
  - `/api/admin/create-invite` (POST): Creates invitation tokens for new users with specific access levels
    - **Parameters:** email, access_level
    - **Authentication:** Requires admin privileges
    - **Returns:** Invite details including token, expiration, and email delivery status
  
  - `/api/register-with-invite` (POST): Registers new users using invitation tokens
    - **Parameters:** token, first_name, last_name, department, position, password, confirm_password
    - **Returns:** Registration confirmation with assigned access level
  
  - `/api/admin-signup` (POST): Creates new administrator accounts
    - **Parameters:** email, first_name, last_name, department, position, password, confirm_password, access_level
    - **Authentication:** Admin-level access required
    - **Returns:** User creation confirmation
  
  - `/api/admin/change-employee-authorization` (POST): Modifies employee authorization settings
    - **Parameters:** employee_email, access_level (0-7), isSuperUser, isHandler, status
    - **Authentication:** Requires admin privileges
    - **Returns:** Updated authorization details
  
  - `/api/login` (POST): Authenticates users and issues JWT tokens
    - **Parameters:** email, password
    - **Returns:** JWT access tokens and user role information

- **Dependencies:** InviteSystem, UserSignup, HandleEmployeeAuthorization, MongoDB for user storage
- **Security:** Implements JWT-based authentication with role-based access control

### 2. qna.py

- **Purpose:** Provides document ingestion and intelligent question-answering through RAG pipeline.
- **Endpoints:**
  - `/api/ingest` (POST): Ingests documents into the vector knowledge base
    - **Parameters:** file (PDF/TXT), description, departments, min_access_level, 
    - **Authentication:** Admin only
    - **Supported Formats:** Single PDF/TXT files 
    - **Returns:** Ingestion summary with file count, chunk count, and processing status
  
  - `/api/index-stats` (GET): Retrieves vector index statistics
    - **Returns:** Total vectors, dimension, index fullness, namespace statistics
  
  - `/ask` (POST): Queries the knowledge base and generates answers
    - **Parameters:** query (15-1000 characters)
    - **Authentication:** Authenticated users
    - **Returns:** Generated answer with source documents and similarity scores
  
  - `/ws/ask` (WebSocket): Streams RAG responses in real-time
    - **Input:** JSON payload with query field
    - **Output:** Streaming tokens of the generated response
    - **Closes:** Connection automatically after response completion

- **Dependencies:** DocumentRetrievalPipeline, Pinecone vector database, reranker model, OpenAI/LLM for generation
- **Access Control:** Documents are filtered based on user department, access level, and specific permissions

### 3. ticket_endpoints.py

- **Purpose:** Manages the complete lifecycle of support tickets from creation to resolution.
- **Endpoints:**
  - `/api/raise_ticket` (POST): Creates a new support ticket
    - **Parameters:** query (25-1000 characters)
    - **Authentication:** Authenticated employees
    - **Process:** Classifies issue → Routes to department → Creates conversation → Sends notification
    - **Returns:** Ticket creation status, assigned handler, notification delivery status
  
  - `/api/ticket-logs` (GET): Retrieves user's ticket history
    - **Parameters:** status (optional filter), limit (default: 50)
    - **Authentication:** Authenticated users
    - **Returns:** List of tickets raised by the requesting user
  
  - `/api/get_tickets_raised` (GET): Retrieves tickets assigned to handler
    - **Parameters:** limit (default: 50)
    - **Authentication:** Handler privileges required
    - **Returns:** Active tickets assigned based on handler's department
  
  - `/api/respond_to_ticket` (POST): Handler responds to tickets
    - **Parameters:** Ticket_ID, Reply_message
    - **Authentication:** Handler privileges required
    - **Process:** Updates status → Stores response → Sends email to employee
    - **Returns:** Ticket ID, updated status, notification delivery status

- **Dependencies:** Email service, database service, PreprocessDataFrame, department routing system
- **Features:** Automated department routing, email notifications, ticket status tracking (To_do, In-Progress, Resolved)


## Data Models (schemas.py)

### User Management
- **User**: Represents user profile with ID, name, email, department, position
- **CreateInviteRequest**: Email and access level for invitation creation
- **CreateInviteResponse**: Invite details with ID, expiration, and email status
- **EmployeeStatus**: Enum for employee status (active/inactive)

### Document Management
- **IngestionResponse**: Document ingestion results with file counts and chunk statistics
- **Department**: Enum for departmental classifications
- **Role**: Enum for access level roles (ALL, MANAGER, SENIOR, etc.)
- **UploadMode**: Enum for upload types (SINGLE, FOLDER)

### Ticket Management
- **ChatResponse**: Ticket creation response with handler and notification status
- **TicketLog**: Complete ticket information including conversation ID, recipient, issue, user info, status
- **TicketStatus**: Enum for ticket states (To_do, In_Progress, Resolved)
- **TicketResponse**: Response structure for ticket operations

### System
- **HealthResponse**: System health status including service availability
- **SchemaResponse**: Schema validation response

## How It Works

### Authentication Flow
1. Admin creates invite with specific access level via `/api/admin/create-invite`
2. System generates unique token and sends invitation email
3. User registers via `/api/register-with-invite` with the token
4. System validates invite, creates user account with assigned permissions
5. User logs in via `/api/login` and receives JWT tokens
6. Subsequent requests include JWT token for authentication and authorization

### Document Ingestion & RAG Pipeline
1. Admin uploads documents via `/api/ingest` with access control settings
2. System processes documents
3. Documents are chunked and embedded using vector embeddings
4. Chunks are stored in Pinecone with metadata (department, access level)
5. When user asks question via `/ask` or `/ws/ask`:
   - Query is preprocessed and potentially rewritten
   - System retrieves relevant chunks filtered by user's permissions
   - Documents are reranked using reranker model
   - SLM generates response using retrieved context
   - Response is returned with source attribution

### Ticket Management Workflow
1. Employee raises ticket via `/api/raise_ticket`
2. System preprocesses query and classifies the issue
3. ML model routes ticket to appropriate department
4. Conversation record is created in database
5. Email notification is sent to department handler
6. Ticket is logged with status "To_do"
7. Handler retrieves assigned tickets via `/api/get_tickets_raised`
8. Handler responds via `/api/respond_to_ticket`
9. System predicts ticket status from response (In-Progress/Resolved)
10. Database is updated and employee receives email notification
11. Employee can track tickets via `/api/ticket-logs`

## Error Handling

The API implements comprehensive error handling with appropriate HTTP status codes:
- `200 OK`: Successful request
- `400 Bad Request`: Invalid input data or parameters
- `401 Unauthorized`: Authentication required or invalid credentials
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `409 Conflict`: Resource already exists (e.g., duplicate user)
- `500 Internal Server Error`: Server-side processing error
- `503 Service Unavailable`: External service failure