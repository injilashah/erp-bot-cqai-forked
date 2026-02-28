# ERP Bot API Documentation

---

## Table of Contents

- [Rate Limiting](#rate-limiting)
1. [Health Check](#1-health-check)
2. [Create Invite](#2-create-invite)
3. [Register with Invite](#3-register-with-invite)
4. [Login](#4-login)
5. [Logout](#5-logout)
6. [Admin Signup](#6-admin-signup)
7. [Change Employee Authorization](#7-change-employee-authorization)
8. [Get List of All Employees](#8-get-all-employees)
9. [Get Employee Details by EmployeeID](#9-get-employee-details-by-id)
10. [Raise Ticket](#10-raise-ticket)
11. [Get Tickets Raised by User](#11-get-tickets-raised-by-user)
12. [Get Tickets Assigned to Handler](#12-get-tickets-assigned-to-handler)
13. [Get Employee Ticket Stats](#13-get-employee-ticket-stats)
14. [Get Handler Ticket Stats](#14-get-handler-ticket-stats)
15. [Respond to Ticket](#15-respond-to-ticket)
16. [Escalate Ticket](#16-escalate-ticket)
17. [Get Ticket Details by Ticket ID](#17-get-ticket-details-by-ticket-id)
18. [Get available departments and roles](#18-get-available-departments-and-roles)
19. [Ingest Document](#19-ingest-document)
20. [Ask Question](#20-ask-question)
21. [Ask Question with Streaming](#21-ask-question-with-streaming)
22. [Clear Cache](#22-clear-cache)

---

## Rate Limiting

The API enforces rate limits to protect availability. Exceeded limits return **HTTP 401** with `"error": "RATE_LIMIT_ERROR"` and a message in the response body.

### Global Rate Limit (all endpoints)

| Setting | Value | Description |
|--------|--------|-------------|
| Limit | 1000 requests | Maximum allowed per window |
| Window | 60 seconds | Fixed 1‑minute window |
| Scope | All endpoints | Applied globally before any route handler |

- **When it applies:** Every request (including `/`, `/docs`, `/health`, and all API routes) counts toward the global limit.
- **When it resets:** The counter uses a **fixed window**. It resets at the start of each 60‑second window (not sliding). After the window rolls over, requests are allowed again.
- **Response:** `401 Too Many Requests` with `{"error": "RATE_LIMIT_ERROR", "message": "Too many requests. Please try again later."}`.

### Login Rate Limit

- **Limit:** 5 login attempts per 15 minutes, per email + IP.
- **Block:** After exceeding, further attempts are blocked for **30 minutes**.
- **Applies to:** [Login](#4-login) only. See that section’s error table for the 401 response.

---

## 1. Health Check

**Endpoint:** `GET /health`

**Description:** Check API health status and service availability

**Access:** Anyone

**Authentication:** None

### Headers

| Key | Value |
|-----|-------|
| - | No headers required |

### Success Response

**Status Code:** `200 OK`

```json
{
  "status": "healthy",
  "database": true,
  "email": true
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| status | string | Overall system status |
| database | boolean | Database connection status |
| email | boolean | Email service configuration status |

### Error Responses

No error responses - this endpoint always returns a health status.

---

## 2. Create Invite

**Endpoint:** `POST /api/admin/create-invite`

**Description:** Create an invitation token for a new user (expires in 72 hours)

**Access:** Admins

**Authentication:** Bearer Token (JWT - Admin only)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_ADMIN_JWT_TOKEN |
| Content-Type | application/json |

### Request Body

```json
{
  "email": "newuser@company.com",
  "access_level": 2
}
```

### Request Parameters

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| email | string | Yes | Valid email address of the invitee (must follow RFC email format standards) |
| access_level | integer | Yes | Access level for the invitee ranging from (0-7). This allows invitee to access authorizted information by asking questions to bot and prevents from accessing critical or confidential information |

### Request Example

```http
POST /api/admin/create-invite
Authorization: Bearer YOUR_ADMIN_JWT_TOKEN
Content-Type: application/json

{
  "email": "newuser@company.com",
  "access_level": 2
}
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "message": "Invitation created",
  "invite_id": "d3f7a649-aebe-4d13-8871-1e4040c347",
  "expires_at": "2025-12-29T12:00:00Z",
  "email_sent": true
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| message | string | Success message |
| invite_id | string | ObjectId ,unique invite identifier |
| expires_at | string | ISO timestamp of expiration |
| email_sent | boolean | Whether invitation email was sent successfully |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 403 | Authorization Error | User does not have admin privileges | Access denied |
| 422 | Validation Error | Email format is invalid | Please enter a valid email address |
| 422 | Validation Error | Access level is not between 0 and 7 | Value must be greater than or equal to the 0 |
| 422 | Validation Error | Access level is not between 0 and 7 | Value must be less than or equal to the 7 |
| 404 | Not Found Error | User not found in database | User not found |
| 409 | Conflict Error | Email address already registered | User with this email already exists |
| 409 | Conflict Error | Active invite already exists | Active invite already exists for this email |
| 500 | Internal Server Error | Failed to create invite in database | Failed to create invite |
| 503 | Service Unavailable Error | Email service is unavailable | Email service unavailable |

### Invite URL Format: 
"base_url/register-with-invite?token={token}"
        
---

## 3. Register with Invite

**Endpoint:** `POST /api/register-with-invite`

**Description:** Complete registration using an invite token

**Access:** Anyone with a valid invitation link can register

**Authentication:** None

### Headers

| Key | Value |
|-----|-------|
| Content-Type | application/json |

### Request Body (application/json)

```json
{
  "token": "6fefd7f4-c75d-43aa-b17a-1fbe8fb1984c",
  "first_name": "John",
  "last_name": "Doe",
  "department": "IT",
  "position": "Software Engineer",
  "password": "SecurePass123",
  "confirm_password": "SecurePass123",
 
}
```

### Request Example

```http
POST /api/register-with-invite
Content-Type: application/json

{
  "token": "6fefd7f4-c75d-43aa-b17a-1fbe8fb1984c",
  "first_name": "John",
  "last_name": "Doe",
  "department": "IT",
  "position": "Software Engineer",
  "password": "SecurePass123",
  "confirm_password": "SecurePass123",
 
}
```

### Request Parameters

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| token | string | Yes | Invite token received via email |
| first_name | string | Yes | First name (1-50 characters) |
| last_name | string | Yes | Last name (1-50 characters) |
| department | string | Yes | User's department (must be one of: IT, HR, Facilities, Branding and Marketing, Media and communications, COI, Trainings, Admin) |
| position | string | Yes | User's job title |
| password | string | Yes | Password (8-100 characters, must contain at least one uppercase letter, one lowercase letter, one number, and one special character from: !@#$%^&*(),.?":{}|<>) |
| confirm_password | string | Yes | Password confirmation (must match password) |

### Success Response

**Status Code:** `200 OK`

```json
{
  "message": "Registration successful. Welcome, John Doe!",
  "access_level": 3
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| message | string | Success message with welcome text |
| access_level | integer | Access level assigned to the new user (0-7) |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 422 | Validation Error | Invite token is invalid or expired | Invalid or expired invite link |
| 422 | Validation Error | Department is not in allowed list | Invalid department. Must be one of: COI, HR, IT, Branding and Marketing, Facilities, Media and communications, All |
| 422 | Validation Error | Password does not meet requirements | Password must be at least 8 characters long |
| 422 | Validation Error | Password does not meet requirements | Password must contain at least one uppercase letter |
| 422 | Validation Error | Password does not meet requirements | Password must contain at least one lowercase letter |
| 422 | Validation Error | Password does not meet requirements | Password must contain at least one number |
| 422 | Validation Error | Password does not meet requirements | Password must contain at least one special character |
| 422 | Validation Error | Password confirmation does not match | Passwords do not match |
| 422 | Validation Error | First name or last name is missing | First name and last name are required |
| 422 | Validation Error | Position field is empty | Position is required |
| 409 | Conflict Error | Email address already registered | User with this email already exists |
| 500 | Internal Server Error | Database operation failed | Failed to create user account |

---

## 4. Login

**Endpoint:** `POST /api/login`

**Description:** Authenticate user with email and password, receive JWT token

**Access:** Anyone

**Authentication:** None

### Headers

| Key | Value |
|-----|-------|
| Content-Type | application/json |

### Request Body (application/json)

```json
{
  "email": "injila.shah@company.com",
  "password": "SuperSecret123"
}
```

### Request Example

```http
POST /api/login
Content-Type: application/json

email=user@company.com
password=UserPassword123
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "name": "XYZABC",
  "email": "XYZABC@gmail.com"
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| access_token | string | JWT access token for API authentication |
| name | string |name of the user|
| email | string | Emailid of the user |

### JWT Token Payload

The JWT access token contains the following user information:

```json
{
  "user_id": "string",        // Unique user identifier
  "access_level": "integer",  // User's access level (0-7)
  "is_admin": "boolean",      // Whether user has admin 
  "is_handler": "boolean",    // Whether user is a ticket 
  "exp": "integer",           // Token expiration timestamp
  "type": "string"            // Token type ("access")
}
```

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Invalid email or password combination | Invalid email or password |
| 401 | Authentication Error | Too many login attempts (rate limit exceeded) | Too many login attempts. Please try again later after 30 minutes. |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 500 | Internal Server Error | Login process failed due to server error | Login failed due to internal server error |

---

## 5. Logout

**Endpoint:** `POST /api/logout`

**Description:** Logout authenticated user by blacklisting their JWT token

**Access:** Authenticated users (employees, handlers, admins)

**Authentication:** Bearer Token (JWT)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |

### Request Body

No request body required - send an empty POST request.

### Request Example

```http
POST /api/logout
Authorization: Bearer YOUR_JWT_TOKEN
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "message": "Logout successful",
  "token_blacklisted": true
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| message | string | Success message confirming logout |
| token_blacklisted | boolean | Always true, indicating the token was successfully blacklisted |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Invalid or missing JWT token | Invalid authorization header |
| 500 | Internal Server Error | Redis blacklist operation failed | Logout failed. Please try again. |

### Notes
- Token is blacklisted in Redis to prevent further use until expiry
- Blacklist duration matches the token's remaining expiry time
- Logout operation fails if Redis blacklisting is unsuccessful
- Successful logout always returns `token_blacklisted: true`
- If Redis is unavailable, the logout operation will fail with an error

---

## 6. Admin Signup

**Endpoint:** `POST /api/admin-signup`

**Description:** Register a new admin user (used for initial setup)

**Authentication:** None

**Description:** Register a new admin user (used for initial setup)

**Authentication:** None

### Headers

| Key | Value |
|-----|-------|
| Content-Type | application/json |

### Request Body (application/json)

```json
{
  
  "first_name": "Injila",
  "last_name": "Shah",
  "email": "admin@company.com",
  "department": "IT",
  "position": "System Administrator",
  "password": "AdminSecretPass123",
  "confirm_password": "AdminSecretPass123",
  "isHandler": false,
  "access_level": 7
}
```

### Request Example

```http
POST /api/admin-signup
Content-Type: application/json

{
  
  "first_name": "Jane",
  "last_name": "Smith",'
  "email": "admin@company.com",
  "department": "IT",
  "position": "System Administrator",
  "password": "SecureAdminPass123",
  "confirm_password": "SecureAdminPass123,
  "isHandler": false,
  "access_level": 7
}
```

### Request Parameters

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| first_name | string | Yes | First name (1-50 characters) |
| last_name | string | Yes | Last name (1-50 characters) |
| email | string | Yes | Valid email address for the admin user (must follow RFC email format standards) |
| department | string | Yes | User's department (must be one of: IT, HR, Facilities, Branding and Marketing, Media and communications, COI, Trainings, Admin) |
| position | string | Yes | User's job title |
| password | string | Yes | Password (8-100 characters, must contain at least one uppercase letter, one lowercase letter, one number, and one special character from: !@#$%^&*(),.?":{}|<>) |
| confirm_password | string | Yes | Password confirmation (must match password) |
| isHandler | boolean | No | Whether user is a handler (defaults to false) |
| access_level | integer | Yes | User's access level (0-7) |

### Success Response

**Status Code:** `200 OK`

```json
{
  "message": "Admin registration successful",
  "user_id": "usr_789012"
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| message | string | Success message confirming admin registration |
| user_id | string | Unique identifier for the newly created admin user |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 422 | Validation Error | Email format is invalid | Invalid email format |
| 422 | Validation Error | Department is not in allowed list | Invalid department. Must be one of: COI, HR, IT, Branding and Marketing, Facilities, Media and communications, All |
| 422 | Validation Error | Password does not meet requirements | Password must be at least 8 characters long |
| 422 | Validation Error | Password does not meet requirements | Password must contain at least one uppercase letter |
| 422 | Validation Error | Password does not meet requirements | Password must contain at least one lowercase letter |
| 422 | Validation Error | Password does not meet requirements | Password must contain at least one number |
| 422 | Validation Error | Password does not meet requirements | Password must contain at least one special character |
| 422 | Validation Error | Password confirmation does not match | Passwords do not match |
| 422 | Validation Error | First name or last name is missing | First name and last name are required |
| 422 | Validation Error | Position field is empty | Position is required |
| 409 | Conflict Error | Email address already exists | Email already exists |
| 500 | Internal Server Error | Database operation failed | Internal server error during admin registration |

---

## 7. Change Employee Authorization

**Endpoint:** `POST /api/admin/change-employee-authorization`

**Description:** Modify employee's authorization settings including access level, admin status, handler status, and account status

**Access:** Admins

**Authentication:** Bearer Token (JWT - Admin only)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_ADMIN_JWT_TOKEN |

### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| employee_email | string | Yes | Email of employee to modify |
| access_level | integer | No | New access level (0-7) |
| isHandler | boolean | No | Set handler status (true/false) |
| status | string | No | Account status (active/inactive) |  --but atlease one of the 4 fields must be provided apart from employ

### Request Example

```http
POST /api/admin/change-employee-authorization?employee_email=employee@company.com&access_level=3&status=active
Authorization: Bearer YOUR_ADMIN_JWT_TOKEN
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "message": "Authorization updated for employee@company.com",
  "changes_made": {
    "access_level": 3,
    "status": "active"
  },
  "updated_by": "admin@company.com"
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| message | string | Success message confirming authorization update with employee email |
| changes_made | object | Object containing the specific changes that were made to employee authorization |
| updated_by | string | Email address of the admin who performed the update |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 403 | Authorization Error | User does not have admin privileges | Access denied |
| 422 | Validation Error | No fields provided for update | At least one field must be provided |
| 422 | Validation Error | Access level is not between 0 and 7 | Value must be greater than or equal to 0 |
| 422 | Validation Error | Access level is not between 0 and 7 | Value must be less than or equal to 7 |
| 422 | Validation Error | Admin trying to modify their own super user status | You cannot modify your own super user status |
| 404 | Not Found Error | Employee not found in database | Employee with email '{email}' not found |
| 500 | Internal Server Error | Database update operation failed | Failed to update employee authorization |
| 500 | Internal Server Error | Unexpected server error during processing | Internal server error |

---

## 8. Get List of  All Employees 

**Endpoint:** `GET /api/admin/get_all_employees`

**Description:** Retrieve comprehensive details of all employees in the system

**Access:** Admins only

**Authentication:** Bearer Token (JWT - Admin only)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_ADMIN_JWT_TOKEN |

### Request Example

```http
GET /api/admin/get_all_employees
Authorization: Bearer YOUR_ADMIN_JWT_TOKEN
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "total_users": 3,
  "users": [
    {
      "id": "507f1f77bcf86cd799439011",
      "name": "John Doe",
      "email": "john.doe@company.com",
      "department": "IT",
      "position": "Software Engineer",
      "access_level": 2,
      "isHandler": false,
      "status": "active"
    },
    {
      "id": "507f1f77bcf86cd799439012",
      "name": "Jane Smith",
      "email": "jane.smith@company.com",
      "department": "HR",
      "position": "HR Manager",
      "access_level": 4,
      "isHandler": true,
      "status": "active"
    }
  ]
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| total_users | integer | Total number of employees in the system |
| users | array | Array of employee detail objects |
| users[].id | string | Unique employee identifier |
| users[].name | string | Employee's full name |
| users[].email | string | Employee's email address |
| users[].department | string | Employee's department |
| users[].position | string | Employee's job position |
| users[].access_level | integer | Employee's access level (0-7) |
| users[].isHandler | boolean | Whether employee is a ticket handler |
| users[].status | string | Account status (active/inactive) |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 403 | Authorization Error | User does not have admin privileges | Access denied |
| 404 | Not Found Error | User not found in database | User not found |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 500 | Internal Server Error | Database query failed | Failed to retrieve user information |

### Notes
- Returns details for all employees regardless of their access level or status
- Only administrators can access this endpoint
- Includes sensitive information like access levels and handler status

---


## 9. Get Employee Details by EmployeeID

**Endpoint:** `GET /api/admin/get_employee_details_by_id`

**Description:** Get detailed information about a specific employee by their ID

**Access:** Admins only

**Authentication:** Bearer Token (JWT - Admin only)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_ADMIN_JWT_TOKEN |

### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| employee_id | string | Yes | Unique employee ID (24 character hex string) |

### Request Example

```http
GET /api/admin/get_employee_details_by_id?employee_id=507f1f77bcf86cd799439011
Authorization: Bearer YOUR_ADMIN_JWT_TOKEN
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "id": "507f1f77bcf86cd799439011",
  "name": "John Doe",
  "email": "john.doe@company.com",
  "department": "IT",
  "position": "Software Engineer",
  "access_level": 2,
  "isHandler": false,
  "status": "active"
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique employee identifier (MongoDB ObjectId as string) |
| name | string | Employee's full name |
| email | string | Employee's email address |
| department | string | Employee's department |
| position | string | Employee's job position |
| access_level | integer | Employee's access level (0-7) |
| isHandler | boolean | Whether employee is a ticket handler |
| status | string | Account status (active/inactive) |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 403 | Authorization Error | User does not have admin privileges | Access denied |
| 404 | Not Found Error | Employee not found in database | User with id {employee_id} not found |
| 500 | Internal Server Error | Database query failed | Error getting user details. Please try again |

---

## 10. Raise Ticket

**Endpoint:** `POST /api/raise_ticket`

**Description:** Create a new support ticket and route it to the appropriate department

**Access:** ALL users who are authenticated including (employees, handlers, admins)

**Authentication:** Bearer Token (JWT)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |
| Content-Type | application/json |

### Request Body

```json
{
  "query": "string"
}
```

### Request Parameters

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| query | string | Yes | User message (25-1000 characters) |

### Request Example

```http
POST /api/raise_ticket
Authorization: Bearer YOUR_JWT_TOKEN
Content-Type: application/json

{
  "query": "I need help with my laptop screen issue"
}
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "ticket_sent": true,
  "handler": "IT",
  "notification_sent": true
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| ticket_sent | boolean | Whether ticket was created successfully |
| handler | string | Department to which the ticket has been assigned |
| notification_sent | boolean | Whether email notification was sent |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 404 | Not Found Error | User not found in database | User not found |
| 404 | Not Found Error | No handler configured to address this ticket |Sorry! currenlty no active handler is configured for '{department_placeholder}' department. |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 422 | Validation Error | Query length is outside allowed range | This field is too short. Minimum length should be 15 characters |
| 422 | Validation Error | Query length is outside allowed range | This field is too long. Maximum length should be 1000 characters |
| 500 | Internal Server Error | Failed to create conversation in database | Unable to create ticket. Please try again. |
| 503 | Service Unavailable Error | Email service is unavailable | Email service unavailable |
| 500 | Internal Server Error | Database logging operation failed | Error logging ticket. Please try again |

---


## 11. Get Tickets Raised by User

**Endpoint:** `GET /api/get_tickets_raised_by_user`

**Description:** Retrieve all tickets raised by the authenticated employee

**Access:** ALL users who are authenticated including (employees, handlers, admins)

**Authentication:** Bearer Token (JWT)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |

### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| status | string | No | Filter by ticket status (To_do, In-Progress, Resolved, Rejected) |
| page | integer | No | Page number (default: 1, minimum: 1) |
| page_size | integer | No | Number of items per page (default: 5, minimum: 1, maximum: 10) |

### Request Example

```http
GET /api/get_tickets_raised_by_user?status=To_do&page=1&page_size=10
Authorization: Bearer YOUR_JWT_TOKEN
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "data": [
    {
      "ticket_id": "507f1f77bcf86cd799439011",
      "recipient_email": "it-support@company.com",
      "recipient_category": "IT",
      "issue": "Issue from John Doe: I need help with laptop issue",
      "ticket_status": "To_do",
      "responses": [
        {
          "response_id": "6992b2a2511293c70dd510e1",
          "content": "sure we will look into it",
          "date": "2026-02-16T11:31:06.392541"
        }],
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:30:00Z",
      "user_info": {
        "user_id": "u_123",
        "name": "John Doe",
        "email": "john@company.com",
        "department": "Engineering",
        "position": "Software Engineer"
      }
    }
  ],
  
  "total": 25,
  "pagination": {
    "page": 1,
    "next": "/api/get_tickets_raised_by_user?page=2&page_size=10",
    "previous": null
  }
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| data | array | Array of ticket objects raised by the authenticated user |
| data[].ticket_id | string | Unique identifier for the ticket |
| data[].recipient_email | string | Email address where the ticket was sent |
| data[].recipient_category | string | Department/category that received the ticket |
| data[].issue | string | The original issue description submitted by the user |
| data[].ticket_status | string | Current status of the ticket (To_do, In-Progress, Resolved, Rejected) |
| data[].response | string | Response from the handler (empty if not yet responded) |
| data[].created_at | string | ISO timestamp when the ticket was created |
| data[].updated_at | string | ISO timestamp when the ticket was last updated |
| data[].user_info | object | Information about the user who raised the ticket |
| data[].user_info.user_id | string | Unique user identifier |
| data[].user_info.name | string | Full name of the user |
| data[].user_info.email | string | Email address of the user |
| data[].user_info.department | string | User's department |
| data[].user_info.position | string | User's job position |
| total | integer | Total number of tickets matching the criteria |
| pagination | object | Pagination information for navigating through results |
| pagination.page | integer | Current page number |
| pagination.next | string/null | URL for the next page (null if no next page) |
| pagination.previous | string/null | URL for the previous page (null if no previous page) |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 404 | Not Found Error | User not found in database | User not found |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 422 | Validation Error | Pagination parameters are invalid | Invalid pagination parameters |
| 500 | Internal Server Error | Database query failed | An unexpected error occurred while fetching ticket logs |

---

## 12. Get Tickets Assigned to Handler

**Endpoint:** `GET /api/get_tickets_assigned_to_handler`

**Description:** Retrieve all active tickets (To_do or In-Progress) assigned to a handler based on their department

**Access:** Handlers

**Authentication:** Bearer Token (JWT)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |

### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| status | string | No | Filter by ticket status (To_do, In-Progress, Resolved, Rejected) |
| page | integer | No | Page number (default: 1, minimum: 1) |
| page_size | integer | No | Number of items per page (default: 5, minimum: 1, maximum: 10) |

### Request Example

```http
GET /api/get_tickets_assigned_to_handler?status=To_do&page=1&page_size=10
Authorization: Bearer YOUR_JWT_TOKEN
```

### Request Example

```http
GET /api/get_tickets_raised?limit=30
Authorization: Bearer YOUR_JWT_TOKEN
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "data": [
    {
      "ticket_id": "507f1f77bcf86cd799439011",
      "employee_name": "John Doe",
      "issue": "Issue from John Doe: Laptop issue",
      "ticket_status": "To_do",
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:40:00Z",
    }
  ],
  "total": 15,
  "pagination": {
    "page": 1,
    "next": "/api/get_tickets_assigned_to_handler?page=2&page_size=10",
    "previous": null
  }
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| data | array | Array of ticket objects assigned to the handler's department |
| data[].ticket_id | string | Unique identifier for the ticket |
| data[].employee_name | string | Name of the employee who raised the ticket |
| data[].issue | string | The original issue description submitted by the user |
| data[].ticket_status | string | Current status of the ticket (To_do, In-Progress, Resolved, Rejected) |
| data[].created_at | string | ISO timestamp when the ticket was created |
| data[].updated_at | string | ISO timestamp when the ticket was updated |
| total | integer | Total number of tickets assigned to the handler's department |
| pagination | object | Pagination information for navigating through results |
| pagination.page | integer | Current page number |
| pagination.next | string/null | URL for the next page (null if no next page) |
| pagination.previous | string/null | URL for the previous page (null if no previous page) |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 403 | Authorization Error | User does not have handler privileges | User is not authorized as handler |
| 404 | Not Found Error | User not found in database | User not found |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 422 | Validation Error | Handler has no department assigned | Handler '{handler_id}' has no department assigned |
| 422 | Validation Error | Pagination parameters are invalid | Invalid pagination parameters |
| 500 | Internal Server Error | Database query failed | Failed to retrieve tickets |

---

## 13. Get Employee Ticket Stats

**Endpoint:** `GET /api/employee_ticket_stats`

**Description:** Retrieve aggregated ticket statistics for the authenticated employee (tickets they have raised). Uses a cached collection to avoid heavy real-time aggregation on MongoDB.

**Access:** All authenticated users (employees, handlers, admins)

**Authentication:** Bearer Token (JWT)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |

### Request Parameters

No query parameters are required.

### Success Response

**Status Code:** `200 OK`

```json
{
  "stats": {
    "To_do": 3,
    "In-Progress": 1,
    "Resolved": 5,
    "Rejected": 0,
    "total_tickets": 9
  }
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| stats | object | Aggregated counts of tickets raised by the authenticated employee, grouped by status and including overall total |
| stats.To_do | integer | Total number of tickets in `To_do` status |
| stats.In-Progress | integer | Total number of tickets in `In-Progress` status |
| stats.Resolved | integer | Total number of tickets in `Resolved` status |
| stats.Rejected | integer | Total number of tickets in `Rejected` status |
| stats.total_tickets | integer | Sum of all tickets across all statuses for the employee |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|------------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 404 | Not Found Error | User not found in database | User not found |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 500 | Internal Server Error | database query failed | Failed to retrieve ticket statistics |

---

## 14. Get Handler Ticket Stats

**Endpoint:** `GET /api/handler_ticket_stats`

**Description:** Retrieve aggregated ticket statistics for the authenticated handler, based on tickets assigned to them (by recipient email). Uses a cached collection to avoid heavy real-time aggregation on MongoDB.

**Access:** Handlers

**Authentication:** Bearer Token (JWT)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |

### Request Parameters

No query parameters are required.

### Success Response

**Status Code:** `200 OK`

```json
{
  "stats": {
    "To_do": 10,
    "In-Progress": 4,
    "Resolved": 20,
    "Rejected": 2,
    "total_tickets": 36
  }
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| stats | object | Aggregated counts of tickets assigned to the handler, grouped by status and including overall total |
| stats.To_do | integer | Total number of tickets in `To_do` status |
| stats.In-Progress | integer | Total number of tickets in `In-Progress` status |
| stats.Resolved | integer | Total number of tickets in `Resolved` status |
| stats.Rejected | integer | Total number of tickets in `Rejected` status |
| stats.total_tickets | integer | Sum of all tickets across all statuses for the handler |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|------------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 403 | Authorization Error | User does not have handler privileges | User is not authorized as handler |
| 404 | Not Found Error | User not found in database | User not found |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 500 | Internal Server Error | database query failed | Failed to retrieve ticket statistics |

---

## 15. Respond to Ticket

**Endpoint:** `POST /api/respond_to_ticket`

**Description:** Handler responds to a ticket, updates status, and notifies employee

**Access:** Handlers

**Authentication:** Bearer Token (JWT)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |
| Content-Type | application/json |

### Request Body

```json
{
  "ticket_id": "string",
  "reply_message": "string"
}
```

### Request Parameters

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| ticket_id | string | Yes | ID of the ticket to respond to (must contain exactly 24 hexadecimal characters: 0-9, a-f) |
| reply_message | string | Yes | Handler's response message |

### Request Example

```http
POST /api/respond_to_ticket
Authorization: Bearer YOUR_JWT_TOKEN
Content-Type: application/json

{
  "ticket_id": "69552f073c5ceca3a7aab49f",
  "reply_message": "We've resolved your laptop issue. Please restart your device."
}
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "Ticket_id": "69552f073c5ceca3a7aab49f",
  "Updated_Status": "Resolved",
  "notification_sent": true
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| Ticket_id | string | ID of the updated ticket |
| Updated_Status | string | New status of the ticket |
| notification_sent | boolean | Whether email was sent to employee who raised the ticket |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 403 | Authorization Error | User does not have handler privileges | User is not authorized as handler |
| 404 | Not Found Error | User not found in database | User not found |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 422 | Validation Error | Response length is outside allowed range | This field is too short. Minimum length should be 15 characters |
| 422 | Validation Error | Response length is outside allowed range | This field is too short. Minimum length should be 1000 characters |
| 404 | Not Found Error | Ticket not found in database | Ticket does not exist. Please check the Ticket_ID provided |
| 500 | Internal Server Error | Database update operation failed | Failed to update ticket logs |
| 500 | Internal Server Error | Conversation update failed | Failed to update response |
| 503 | Service Unavailable Error | Email service is unavailable | Email service unavailable |
| 503 | Service Unavailable Error | Ticket status prediction service is unavailable | Ticket status prediction service is unavailable. Please try again later |

---

## 16. Escalate Ticket

**Endpoint:** `POST /api/escalate_ticket`

**Description:** Escalate a ticket to a different department

**Access:** Handlers only

**Authentication:** Bearer Token (JWT)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |
| Content-Type | application/json |

### Request Body

```json
{
  "ticket_id": "string",
  "new_department": "string"
}
```

### Request Parameters

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| ticket_id | string | Yes | ID of the ticket to escalate (must be a 24-character hexadecimal string) |
| new_department | string | Yes | Target department (must be one of: COI, HR, IT, Branding and Marketing, Facilities, Media and communications, Trainings, Admin) |

### Request Example

```http
POST /api/escalate_ticket
Authorization: Bearer YOUR_JWT_TOKEN
Content-Type: application/json

{
  "ticket_id": "69552f073c5ceca3a7aab49f",
  "new_department": "HR"
}
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "ticket_id": "69552f073c5ceca3a7aab49f",
  "new_department": "HR",
  "new_handler_email": "hr-support@company.com",
  "notification_sent": true
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| ticket_id | string | ID of the escalated ticket |
| new_department | string | Department the ticket was escalated to |
| new_handler_email | string | Email of the handler in the new department |
| notification_sent | boolean | Whether email notification was sent to the new handler |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 403 | Authorization Error | User does not have handler privileges | User is not authorized as handler |
| 404 | Not Found Error | User not found in database | User not found |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 422 | Validation Error | Invalid ticket ID format | Invalid ticket ID format. Must be a 24-character hexadecimal string. |
| 409 | Conflict Error | Ticket already assigned to this department | Ticket is already assigned to this department |
| 404 | Not Found Error | Ticket not found | Ticket not found in database |
| 500 | Internal Server Error | Escalation failed | Failed to escalate ticket |

---

## 17. Get Ticket Details by Ticket ID

**Endpoint:** `GET /api/get_ticket_details_by_ticket_id`

**Description:** Get detailed information about a specific ticket

**Access:** ALL users who are authenticated includes employees and  handlers

**Authentication:** Bearer Token (JWT)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |

### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| ticket_id | string | Yes | Unique ticket ID (24 character hex string) |

### Request Example

```http
GET /api/get_ticket_details_by_ticket_id?ticket_id=507f1f77bcf86cd799439011
Authorization: Bearer YOUR_JWT_TOKEN
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "id": "507f1f77bcf86cd799439011",
  "recipient_email": "it-support@company.com",
  "recipient_category": "IT",
  "issue": "Issue from John Doe: Laptop screen issue",
  "user_info": {
    "user_id": "usr_123",
    "name": "John Doe",
    "email": "john@company.com",
    "department": "Engineering",
    "position": "Software Engineer"
  },
  "ticket_status": "To_do",
  "created_at": "2024-01-15T10:30:00Z",
  "responses": [
    {
      "response_id": "6992b2a2511293c70dd510e1",
      "content": "sure we will look into it",
      "date": "2026-02-16T11:31:06.392541"
    }],
  "updated_at": "2024-01-15T11:00:00Z"
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique ticket identifier (MongoDB ObjectId as string) |
| conv_id | string | Conversation ID related to this ticket |
| recipient_email | string | Email ID where the ticket was sent |
| recipient_category | string | Department or team receiving the ticket |
| issue | string | The actual email content sent |
| user_info | object | Details of the user who raised the ticket |
| user_info.user_id | string | Unique user identifier |
| user_info.name | string | Full name of the user |
| user_info.email | string | Email address of the user |
| user_info.department | string | User's department |
| user_info.position | string | User's job position |
| ticket_status | string | Current status of the ticket (To_do, In-Progress, Resolved, Rejected) |
| created_at | string | ISO timestamp when the ticket was created |
| response | string | Response from the handler (null if not yet responded) |
| updated_at | string | ISO timestamp when the ticket was last updated |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 404 | Not Found Error | Ticket not found or access denied | Ticket not found |
| 422 | Validation Error | Invalid ticket ID format | Invalid ticket ID format. Must be a 24-character hexadecimal string. |
| 500 | Internal Server Error | Database query failed | Failed to retrieve ticket details |

---

## 18. Get available departments and roles

**Endpoint:** `GET /api/get_available_departments_and_roles`

**Description:** Get available departments and roles so that admin can refer to that while ingesting docs

**Access:** Admins

**Authentication:** Bearer Token (JWT - Admin only)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_ADMIN_JWT_TOKEN |

### Request Example

```http
GET /api/schema
Authorization: Bearer YOUR_ADMIN_JWT_TOKEN
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "departments": [
    "COI",
    "HR",
    "IT",
    "Branding and Marketing",
    "All"
    "Facilities",
    "Media and communications",
    "Trainings"
    
  ],
  "roles": [
    {"role": "INTERN", "level": 1},
    {"role": "JUNIOR", "level": 2},
    {"role": "SENIOR", "level": 3},
    {"role": "LEAD", "level": 4},
    {"role": "MANAGER", "level": 5},
    {"role": "DIRECTOR", "level": 6},
    {"role": "C_LEVEL", "level": 7},
    {"role": "ALL", "level": 0}
  ]
}
```

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 403 | Authorization Error | User does not have admin privileges | Access denied |
| 404 | Not Found Error | User not found in database | User not found |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |

---

## 19. Ingest Document

**Endpoint:** `POST /api/ingest`

**Description:** Upload and ingest documents (single pdf file)  into the system

**Access:** Handlers

**Authentication:** Bearer Token (JWT - Admin only)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_ADMIN_JWT_TOKEN |
| Content-Type | multipart/form-data |

### Request Body (multipart/form-data)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| file | file | Yes | PDF or Txt |
| description | string | No | Document description |
| departments | string | Yes | Which Departments are authoized to access this document  (e.g "HR", "IT") |
| min_access_level | integer | Yes | Minimum access level required to view this document. Lower numbers allow access to more employees. Level 0 = all employees, Level 7 = only highest-level executives. This controls document visibility based on employee hierarchy and clearance level. |

### Request Example

```http
POST /api/ingest
Authorization: Bearer YOUR_ADMIN_JWT_TOKEN
Content-Type: multipart/form-data

file: PDF
description: Employee handbook 2025
departments: HR
min_access_level: 0

```

### Success Response

**Status Code:** `200 OK`

```json
{
  "message": "Document 'handbook.pdf' ingested with 45 chunks",
  "files_processed": ["handbook.pdf"]
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| message | string | Success message confirming document ingestion with processing details |
| files_processed | array | List of successfully processed file names |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 403 | Authorization Error | User does not have handler privileges | User is not authorized as handler |
| 404 | Not Found Error | User not found in database | User not found |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 422 | Validation Error | File type is not supported | Unsupported file type. Allowed: .pdf, .txt |
| 422 | Validation Error | No valid files found for processing | No valid PDF or TXT files found |
| 422 | Validation Error | Department is not in allowed list | Invalid department. Must be one of: COI, HR, IT, Branding and Marketing, Facilities, Media and communications, All |
| 422 | Validation Error | Access level is not between 0 and 7 | Access level must be between 0 and 7 |
| 500 | Internal Server Error | Document ingestion process failed | Document ingestion failed |
| 500 | Internal Server Error | Vector database operation failed | Unexpected error during document ingestion |

---

## 20. Ask Question

**Endpoint:** `POST /ask_question`

**Description:** Ask a question to the Bot and get an AI-generated answer based on company documents

**Access:** ALL users who are authenticated including (employees, handlers, admins)

**Authentication:** Bearer Token (JWT)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |
| Content-Type | application/json |

### Request Body

```json
{
  "query": "string"
}
```

### Request Parameters

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| query | string | Yes | User question (15-1000 characters) |

### Request Example

```http
POST /ask
Authorization: Bearer YOUR_JWT_TOKEN
Content-Type: application/json

{
  "query": "What is our company's vacation policy"
}
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "answer": "Based on the company handbook, employees are entitled to 20 days of paid vacation per year. Additional details include...",

}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| Answer | string | AI-generated answer based on retrieved documents |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 404 | Not Found Error | User not found in database | User not found |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 422 | Validation Error | Query length is outside allowed range | This field is too short. Minimum length should be 15 characters |
| 422 | Validation Error | Query length is outside allowed range | This field is too long. Maximum length should be 1000 characters |
| 500 | Internal Server Error | Document retrieval process failed | Failed to retrieve documents |
| 500 | Internal Server Error | Response generation process failed | Internal Server Error |

---

## 21. Ask Question with Streaming

**Endpoint:** `WebSocket /ws/ask_question_with_streaming`

**Description:** Ask questions via WebSocket connection for real-time streaming responses

**Access:** ALL users who are authenticated including (employees, handlers, admins)

**Authentication:** Bearer Token (JWT) - Pass in Authorization header

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |

### Connection Example

```javascript
const ws = new WebSocket('wss://api.yourproject.com/ws/ask_question_with_streaming');

ws.onopen = () => {
  ws.send(JSON.stringify({
    "request.query": "What is the company's remote work policy?"
  }));
};

ws.onmessage = (event) => {
  console.log('Received:', event.data);
  // Tokens arrive one at a time for streaming effect
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};

ws.onclose = () => {
  console.log('Connection closed');
};
```

### Message Format

**Send:**
```json
{
  "request.query": "Your question here"
}
```

**Receive:**
- **Direct Answer**: Complete answer sent as single text message (from chat history/memory), connection closes after
- **Streaming Response**: Individual tokens sent as plain text strings for real-time display
- **No Results**: "Sorry! No relevant information found." message, connection closes normally after
- **Error Messages**: Plain text error messages sent before connection closure

### Error Handling

#### Authentication Errors
- **Connection Close Code**: 1008 (Policy Violation)
- **Messages**:
  - `Authentication failed: Authorization header missing`
  - `Authentication failed: Invalid authorization header`
  - `Authentication failed: Session expired`
  - `Authentication failed: Session revoked`

#### Validation Errors
- **Connection Close Code**: 1003 (Unsupported Data)
- **Messages**:
  - `Invalid request format` (when payload is not a JSON object)
  - `Invalid request payload` (when request.query is missing or empty)

#### User Errors
- **Connection Close Code**: 1011 (Internal Error)
- **Messages**:
  - `User not found`
  - `Your account has been deactivated. Please contact admin.`

#### Processing Errors
- **Connection Close Code**: 1011 (Internal Error)
- **Messages**:
  - `Failed to generate response` (when streaming generation fails)
  - `Unexpected server error occurred` (for unexpected errors)

#### Connection Errors
- **WebSocket Disconnect**: Client disconnection handled gracefully with logging
- **Unexpected Errors**: "Unexpected server error occurred" message sent before connection closes with code 1011

#### Connection Behavior
- **Successful Responses**: Connection closes automatically after sending complete answer (direct answers) or finishing streaming
- **No Results**: Connection closes normally (code 1000) after sending the no-results message

---

## 22. Clear Cache

**Endpoint:** `POST /api/qna/clear_cache`

**Description:** Clears the Redis conversation cache for the authenticated user.

**Access:** All authenticated users

**Authentication:** Bearer Token (JWT)

### Headers

| Key | Value |
|-----|-------|
| Authorization | Bearer YOUR_JWT_TOKEN |

### Request Body

No request body required.

### Request Example

```http
POST /clear_cache
Authorization: Bearer YOUR_JWT_TOKEN
```

### Success Response

**Status Code:** `200 OK`

```json
{
  "message": "Cache cleared successfully"
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| message | string | Success message |

### Error Responses

| Status Code | Error Type | Description | Human-readable message |
|-------------|------------|-------------|----------------------|
| 401 | Authentication Error | Authentication token missing or invalid | Invalid authorization header |
| 401 | Authentication Error | Authentication token has expired | Session expired |
| 401 | Authentication Error | Authentication token has been revoked | Session Token has been revoked |
| 404 | Not Found Error | User not found in database | User not found |
| 403 | Authorization Error | User account has been deactivated | Your account has been deactivated. Please contact admin for further assistance |
| 500 | Internal Server Error | Redis cache operation failed | Failed to clear cache |

---

## Error Format

All error responses across all the endpoints follow this standard format:

```json
{
  "status_code": 404,
  "content": {
    "error": "STRING_ERROR_CODE",
    "message": "Human readable error message"
  }
}
```

### Standard Error Codes

| Error Code | HTTP Status | Description |
|------------|-------------|-------------|
| `VALIDATION_ERROR` | 422 | Input validation failed (invalid format, missing fields, etc.) |
| `AUTHENTICATION_ERROR` | 401 | Authentication failed (invalid credentials, expired token, etc.) |
| `AUTHORIZATION_ERROR` | 403 | Authorization failed (insufficient permissions, access denied) |
| `NOT_FOUND` | 404 | Resource not found (user, ticket, document, etc.) |
| `CONFLICT` | 409 | Resource conflict (duplicate email, already exists, etc.) |
| `RATE_LIMIT_ERROR` | 401 | Rate limit exceeded. Global: 1000 requests per minute across all endpoints. Login: 5 attempts per 15 minutes (30 min block after exceed). |
| `SERVICE_UNAVAILABLE` | 503 | External service unavailable (email, AI service, etc.) |
| `INTERNAL_SERVER_ERROR` | 500 | Internal server error occurred |

### Validation Error(422) Response Format

For validation errors (HTTP 422), the response groups errors by field name.
These errors arise when there is any validation error in Request body.

#### Generic Format

```json
{
  "error": "VALIDATION_ERROR",
  "message": {
    "field_name_1": [
      "Error message 1",
      "Error message 2"
    ],
    "field_name_2": [
      "Error message 1"
    ]
  }
}
```

#### Example

```json
{
  "error": "VALIDATION_ERROR",
  "message": {
    "email": [
      "Please enter a valid email address"
    ],
    "password": [
      "This field is required"
    ],
    "access_level": [
      "Value is out of allowed range"
    ]
  }
}
```

Where:
- **Keys**: Field names that have validation errors
- **Values**: Arrays of user friendly error messages for each field
---

## Available Departments

- COI
- HR
- IT
- All
- Branding and Marketing
- Facilities
- Media and communications
- Trainings


---

## Available Roles and Access Levels

| Role | Level | Description |
|------|-------|-------------|
| ALL | 0 | All employees |
| INTERN | 1 | Intern level |
| JUNIOR | 2 | Junior level |
| SENIOR | 3 | Senior level |
| LEAD | 4 | Lead level |
| MANAGER | 5 | Manager level |
| DIRECTOR | 6 | Director level |
| C_LEVEL | 7 | C-Level executives |

---

## Ticket Status

- **To_do**: Ticket has been created and is waiting to be addressed
- **In-Progress**: Handler is actively working on the ticket
- **Resolved**: Issue has been resolved
- **Rejected**: Ticket was rejected (with reason provided)

---

