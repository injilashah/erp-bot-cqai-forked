# Unit Tests for TRS Module

This directory contains unit tests for the Ticket Raising System (TRS) backend module.

## Test Files

- `db_services_tests.py` - Tests for DatabaseService class
- `email_service_tests.py` - Tests for EmailService class
- `Vector_search_unit_tests.py` - Tests for vector search routing functionality

## Running Tests

### Option 1: Run all tests using unittest discover (with pattern)

```bash
cd source/backend_trs_module
python -m unittest discover -s unit_test_trs -p "*_tests.py" -v
```

Or from project root:
```bash
cd source/backend_trs_module
../../venv/bin/python -m unittest discover -s unit_test_trs -p "*_tests.py" -v
```

### Option 2: Run specific test file

```bash
cd source/backend_trs_module
python -m unittest unit_test_trs.db_services_tests -v
python -m unittest unit_test_trs.email_service_tests -v
python -m unittest unit_test_trs.Vector_search_unit_tests -v
```

### Option 3: Run with pytest

```bash
cd source/backend_trs_module
PYTHONPATH=. python -m pytest unit_test_trs/ -v
```

### Option 4: Run test file directly

```bash
cd source/backend_trs_module
python unit_test_trs/db_services_tests.py
```

## Test Structure

All test files include proper path setup to import from the `app` module:
- Tests import from `app.models.schemas` (MessageRole, User, etc.)
- Tests import from `app.services.db_services` (DatabaseService)
- Tests import from `app.services.email_service` (EmailService)
- Tests import from `vector_search_for_routing` module (PreprocessDataFrame, retrieve_department, etc.)

## Test Coverage

### DatabaseService Tests
- User retrieval by employee ID
- Conversation creation and updates
- Ticket logging and retrieval
- Handler-side ticket operations
- Status updates and response handling

### EmailService Tests
- Email service initialization and configuration
- Sending issue emails to handlers
- Sending response emails to employees
- Status prediction using HuggingFace API
- Error handling for SMTP operations

### Vector Search Tests
- Text preprocessing (filler removal, normalization)
- Department retrieval from Pinecone
- Similarity threshold validation (0.1 / 10%)
- Pinecone index initialization

## Requirements

Make sure all dependencies are installed in the virtual environment:
- fastapi
- motor
- pymongo
- python-dotenv
- pydantic
- logfire
- pinecone
- scikit-learn
- requests
- And other dependencies from requirements.txt

## Notes

- All tests use mocking to avoid requiring actual database/email/Pinecone connections
- Tests are designed to run in isolation
- Async tests use `unittest.IsolatedAsyncioTestCase`
- Mock patches use full module paths (e.g., `app.services.email_service.smtplib.SMTP`)

