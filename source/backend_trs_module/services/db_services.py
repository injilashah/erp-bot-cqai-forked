import logfire
from bson import ObjectId
from typing import Dict
from datetime import datetime
from schemas import Message,InternalServerError,ValidationError,APIException, NotFoundError
from auth.authentication import authenticate_user
from auth.authorization import authorize_handler
from pymongo import ReturnDocument
class DatabaseService:
    """
    Service layer for MongoDB operations.
    Handles users, conversations, tickets, and handler workflows.
    """
    
    def __init__(self,database):
      """
    Initialize the database service.

    Args:
        database: Async MongoDB database instance.
    """
      self.db= database
      logfire.info("DatabaseService initialized")

    
   
    @logfire.instrument("Log ticket creation")       
    async def log_ticket(self, ticket_log_data: Dict) -> str:
        """
        Insert a new ticket log into the database.

        Persists ticket metadata and creation timestamp.
        Returns ticket log ID.
        """
        try:
            Ticket_logs = {
                **ticket_log_data,
                "responses": [],
                "created_at": datetime.now()
            }
            with logfire.span("Insert ticket log into MongoDB"):
                result = await self.db.Ticket_logs.insert_one(Ticket_logs)
            logfire.debug("Ticket log inserted", Ticket_id=str(result.inserted_id))
            return str(result.inserted_id)
        except Exception as e:
            logfire.error("Error logging ticket", error=str(e))
            raise InternalServerError("Error logging ticket. Please try again")
        
    @logfire.instrument("Get ticket logs for user")
    async def get_ticket_logs(
        self,
        employee_id: str,
        status: list | None,
        limit: int,
        offset: int
    ) -> tuple[list[dict], int]:
        """
        Retrieve tickets raised by a user.
        Returns (logs, total_count).
        
        Args:
            employee_id: User ID to filter tickets by
            status: List of status strings to filter by, or None to return all statuses
            limit: Maximum number of tickets to return
            offset: Pagination offset
        """
        try:
            await authenticate_user(employee_id, self.db)
            if limit <= 0 or offset < 0:
                raise ValidationError("Invalid pagination parameters")

            query = {"user_info.user_id": employee_id}
            if status:
                query["ticket_status"] = {"$in": status}

            with logfire.span(
                "Querying ticket logs",
                Employee_ID=employee_id,
                Status=status,
                Limit=limit,
                Offset=offset
            ):
                total_count = await self.db.Ticket_logs.count_documents(query)

                pipeline = [
                    {"$match": query},
                    {
                        "$addFields": {
                            "sortDate": {"$ifNull": ["$updated_at", "$created_at"]}
                        }
                    },
                    {"$sort": {"sortDate": -1}},
                    {"$skip": offset},
                    {"$limit": limit}
                ]
                cursor = self.db.Ticket_logs.aggregate(pipeline)

                def _normalize_responses(log: dict) -> list:
                    """Return list of {response_id, content, date} from responses array."""

                    def _to_date_str(val):
                        if val is None:
                            return ""
                        return val.isoformat() if hasattr(val, "isoformat") else str(val)

                    responses = log.get("responses", [])
                    return [
                        {
                            "response_id": r.get("response_id", ""),
                            "content": r.get("content", ""),
                            "date": _to_date_str(r.get("date")),
                        }
                        for r in responses
                    ]

                logs = [
                    {
                        "ticket_id": str(log.get("_id")),
                        "recipient_email": log.get("recipient_email"),
                        "recipient_category": log.get("recipient_category"),
                        "issue": log.get("issue"),
                        "ticket_status": log.get("ticket_status"),
                        "responses": _normalize_responses(log),
                        "created_at": log.get("created_at"),
                        "updated_at": log.get("updated_at"),
                        "user_info": log.get("user_info", {})
                    }
                    async for log in cursor
                ]
            logfire.debug(
                "Ticket logs fetched",
                count=len(logs),
                total_count=total_count
            )

            return logs, total_count

        except APIException:
           
            raise

        except Exception as e:
            logfire.error(
                "Failed to fetch ticket logs",
                error=str(e),
                Employee_ID=employee_id,
                exc_info=True
            )
            raise InternalServerError(
            "Unable to retrieve tickets at the moment."
            )
    
    @logfire.instrument("Get tickets assigned to handler")
    async def get_tickets_raised(
        self,
        handler_id: str,
        status: list | None,
        limit: int,
        offset: int
    ) -> tuple[list[dict], int]:
        """
        Retrieve active tickets assigned to a handler’s department.

        Returns tickets with optional status filtering.
        
        Args:
            handler_id: Handler ID to get department from
            status: List of status strings to filter by, or None to return all statuses
            limit: Maximum number of tickets to return
            offset: Pagination offset
        """

        try:
        
            user = await authorize_handler(handler_id, self.db)

            department = user.get("department")
            if not department:
                raise ValidationError(f"Handler '{handler_id}' has no department assigned")

            if limit <= 0 or offset < 0:
                raise ValidationError("Invalid pagination parameters")

            query = {"recipient_category": department}
            if status:
                query["ticket_status"] = {"$in": status}

            total_count = await self.db.Ticket_logs.count_documents(query)

            ticket_logs = []
            with logfire.span(
                "Querying active tickets",
                Handler_ID=handler_id,
                Department=department
            ):
                pipeline = [
                    {"$match": query},
                    {
                        "$addFields": {
                            "sortDate": {"$ifNull": ["$updated_at", "$created_at"]}
                        }
                    },
                    {"$sort": {"sortDate": -1}},
                    {"$skip": offset},
                    {"$limit": limit}
                ]
                cursor = self.db.Ticket_logs.aggregate(pipeline)

                async for log in cursor:
                    ticket_logs.append({
                        "ticket_id": str(log.get("_id")),
                        "employee_name": log.get("user_info", {}).get("name", "N/A"),
                        "issue": log.get("issue"),
                        "ticket_status": log.get("ticket_status"),
                        "created_at": log.get("created_at"),
                        "updated_at": log.get("updated_at"),    
                    })

            logfire.debug(
                "Active tickets fetched",
                count=len(ticket_logs),
                total_count=total_count
            )
            return ticket_logs, total_count

        except ValidationError:
            raise

        except Exception as e:
            logfire.error(
                "Error retrieving tickets raised",
                error=str(e),
                Handler_ID=handler_id,
                exc_info=True
            )
            
            raise InternalServerError(
                message=f"Failed to retrieve tickets: {str(e)}",
                user_message="Unable to fetch tickets at the moment. Please try again later."
            )

    @logfire.instrument("Get handler email by department")
    async def get_handler_email(self, department: str) -> str:
        """
        Retrieve handler email from the users collection.

        Looks up a user with matching department and isHandler=True.
        Falls back to Admin department handler if no match found.
        """
        user = await self.db.users.find_one(
            {"department": department, "isHandler": True},
            {"email": 1}
        )
        if user and user.get("email"):
            return user["email"]

        # Fallback to Admin handler
        admin_user = await self.db.users.find_one(
            {"isSuperUser": True, "isHandler": True},
            {"email": 1}
        )
        if admin_user and admin_user.get("email"):
            return admin_user["email"]

        logfire.warning("No handler found for department", department=department)
        raise NotFoundError(f"Sorry! currenlty no active handler is configured for '{department}' department.")

    async def get_ticket_info(self, ticket_id: str, handler_id: str) -> dict:
        """
        Fetch full ticket information by Ticket ID.

        Returns raw ticket log document.
        """
        
        # Authorize handler
        await authorize_handler(handler_id, self.db)
        ticket_log = await self.db.Ticket_logs.find_one(
            {"_id": ObjectId(ticket_id)}
        )

        if not ticket_log:
            logfire.debug("No ticket log found", Ticket_id=ticket_id)
            raise NotFoundError(f"Ticket with ID '{ticket_id}' not found")

        logfire.debug("Ticket log fetched", Ticket_id=ticket_id)
        return ticket_log


    @logfire.instrument("Update ticket Status and Response")
    async def update_ticket_logs(self, ticket_id: str, status: str, response: str) -> bool:
        """
        Append a new handler response and update ticket status.

        Uses $push to add to responses array; each item has response_id, content, date.
        """

        try:
            response_item = {
                "response_id": str(ObjectId()),
                "content": response,
                "date": datetime.now(),
            }
            with logfire.span("Updating ticket log status", Ticket_id=ticket_id):
                await self.db.Ticket_logs.update_one(
                    {"_id": ObjectId(ticket_id)},
                    {
                        "$push": {"responses": response_item},
                        "$set": {
                            "ticket_status": status,
                            "updated_at": datetime.now(),
                        },
                    },
                )
            return True

        except Exception as e:
            logfire.error("Error updating ticket logs", error=str(e))
            raise InternalServerError("Failed to update response")


    async def escalate_and_update_ticket_info(self,ticket_id:str,new_department:str):
        # Ensure the ticket exists and is currently assigned to this handle
        print("NEW DEPARTMENT", new_department)
        new_recipient_email = await self.get_handler_email(new_department)
        
        update_fields = {
            "recipient_email": new_recipient_email,
            "recipient_category": new_department,
            "ticket_status": "To_do",
        }
        updated_ticket = await self.db.Ticket_logs.find_one_and_update(
            {"_id": ObjectId(ticket_id)},
            {"$set": update_fields},
            return_document=ReturnDocument.AFTER
        )
        if updated_ticket is None:
            raise NotFoundError("Ticket not found")
            
        return new_recipient_email, updated_ticket
       

