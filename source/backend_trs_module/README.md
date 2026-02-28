# TRS Module (Ticket Raising System)

This module contains the ticket-routing logic that now runs inside the unified `main.py` FastAPI application. Handlers can raise, view, and respond to tickets while the system automatically routes incoming user queries to IT, HR, Facilities, or Admin based on vector search + email notifications.

## Core Capabilities

- **Vector Search Routing**: Uses Pinecone-backed routing to pick the right department and handler.
- **Ticket Lifecycle**: Tracks `To_do`, `In-Progress`, `Resolved`, and `Rejected` states in MongoDB.
- **Email Notifications**: Sends notifications through Resend (or SMTP fallback) for ticket creation and responses.
- **Audit Logging**: Every action is logged via Logfire and persisted for handler reports.

## Environment Variables

Define these keys in the project root `.env` (see the root README for the full list). Only include the ones you need locally.

```env
# MongoDB
MONGODB_URL=<your-mongo-url>

# Pinecone (routing)
PINECONE_API_KEY=<key>
PINECONE_INDEX_NAME=trs-routing-index

# Email (Resend primary, SMTP fallback)
RESEND_API_KEY=<resend-key>
SENDER_EMAIL=verified@example.com
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=<smtp-user>
SMTP_PASSWORD=<smtp-password>

# Handler emails
HR_EMAIL=hr-team@company.com
IT_EMAIL=it-support@company.com
FACILITIES_EMAIL=facilities@company.com
ADMIN_EMAIL=admin@company.com
COI_EMAIL=coi@company.com
TRAININGS_EMAIL=trainings@company.com

# Optional observability
LOGFIRE_TOKEN=<token>
```

## Running (via unified server)

From the repository root:

```bash
python main.py
```

The API listens on `http://127.0.0.1:8502`; documentation is available at `/docs` (Swagger) and `/redoc`.

## Important Endpoints (defined in `app/routes.py`)

- `GET /health` — Returns database/email health flags.
- `POST /api/chat/message` — Raises a ticket (`query`, `Employee_ID`). Responds with handler department and notification status.
- `GET /api/ticket-logs` — Lists tickets by employee (query params: `Employee_ID`, optional `status`, `limit`).
- `GET /api/get_tickets_raised` — Handler endpoint to list assigned tickets (query params: `handler_email`, optional filters).
- `POST /api/respond_to_ticket` — Handlers update ticket status and send responses (`ticket_id`, `handler_email`, `response_message`, optional `status`).

## Diagrams

### Query Data Flow
![Query Data flow diagrams](images/query_data_flow.png)

### Status Data Flow
![Status Data flow diagrams](images/status_data_flow.png)

## Project Structure

```
source/backend_trs_module/
├── services/                  # db_services/email_service (used by the router)
├── vector_search_for_routing/ # preprocess, retrieve, utilities for routing
├── unit_test_trs/             # Unit tests for db/email services and vector routing
├── streamlit_app.py           # Optional Streamlit UI (standalone)
├── run_streamlit.sh           # Convenience script
└── README.md                  # This file
```

Most of the logic is consumed by the unified `app/routes.py` router; refer to that file for detailed behavior.
