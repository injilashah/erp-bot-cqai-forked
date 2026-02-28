import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from bson import ObjectId
import sys
import os

parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)
from src.schemas import MessageRole
from src.services.db_services import DatabaseService


class TestDatabaseService(unittest.IsolatedAsyncioTestCase):
    """Async test cases for DatabaseService class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_db = MagicMock()
        self.db_service = DatabaseService(self.mock_db)
        
        # Sample user data
        self.sample_user = {
            "Employee_ID": "EMP001",
            "Name": "John Doe",
            "Department": "IT",
            "Designation": "Software Engineer",
            "Email": "john.doe@company.com"
        }
        
        # Sample MongoDB user document
        self.sample_user_doc = {
            "_id": ObjectId(),
            "Employee_ID": "EMP001",
            "Name1": "John Doe",
            "Department": "IT",
            "Designation": "Software Engineer",
            "Email": "john.doe@company.com"
        }
    
    async def test_get_user_by_employee_id_success(self):
        """Test successful user retrieval by employee ID"""
        # Mock the database response
        self.mock_db.employee_data.find_one = AsyncMock(return_value=self.sample_user_doc)
        
        result = await self.db_service.get_user_by_employee_id("EMP001")
        
        # Assertions
        self.assertIsNotNone(result)
        self.assertEqual(result["Employee_ID"], "EMP001")
        self.assertEqual(result["Name"], "John Doe")
        self.assertEqual(result["Department"], "IT")
        self.assertEqual(result["Email"], "john.doe@company.com")
        
        # Verify the method was called with correct parameter
        self.mock_db.employee_data.find_one.assert_called_once_with({"Employee_ID": "EMP001"})
    
    async def test_get_user_by_employee_id_not_found(self):
        """Test user retrieval when employee ID doesn't exist"""
        self.mock_db.employee_data.find_one = AsyncMock(return_value=None)
        
        result = await self.db_service.get_user_by_employee_id("INVALID_ID")
        
        self.assertIsNone(result)
    
    async def test_get_user_by_employee_id_missing_fields(self):
        """Test user retrieval with missing optional fields"""
        user_doc_missing_fields = {
            "_id": ObjectId(),
            "Employee_ID": "EMP002",
            "Name1": "Jane Smith",
            "Email": "jane.smith@company.com"
            # Department and Designation missing
        }
        
        self.mock_db.employee_data.find_one = AsyncMock(return_value=user_doc_missing_fields)
        
        result = await self.db_service.get_user_by_employee_id("EMP002")
        
        self.assertIsNotNone(result)
        self.assertEqual(result["Department"], "N/A")
        self.assertEqual(result["Designation"], "N/A")
    
    async def test_get_user_by_employee_id_exception(self):
        """Test exception handling in user retrieval"""
        self.mock_db.employee_data.find_one = AsyncMock(side_effect=Exception("Database error"))
        
        result = await self.db_service.get_user_by_employee_id("EMP001")
        
        self.assertIsNone(result)
    
    async def test_create_conversation_success(self):
        """Test successful conversation creation"""
        mock_inserted_id = ObjectId()
        mock_result = MagicMock()
        mock_result.inserted_id = mock_inserted_id
        
        self.mock_db.conversations.insert_one = AsyncMock(return_value=mock_result)
        
        initial_message = "I need help with my laptop"
        department = "IT"
        conversation_id, conversation = await self.db_service.create_conversation(
            self.sample_user, 
            initial_message,
            department
        )
        
        # Assertions
        self.assertEqual(conversation_id, str(mock_inserted_id))
        self.assertEqual(conversation["Employee_ID"], "EMP001")
        self.assertEqual(conversation["Name"], "John Doe")
        self.assertEqual(conversation["messages"][0]["User_Query"], initial_message)
        self.assertEqual(conversation["messages"][0]["role"], "user")
        
        # Verify insert was called
        self.mock_db.conversations.insert_one.assert_called_once()
    
    async def test_create_conversation_exception(self):
        """Test exception handling in conversation creation"""
        self.mock_db.conversations.insert_one = AsyncMock(
            side_effect=Exception("Insert failed")
        )
        
        conversation_id, conversation = await self.db_service.create_conversation(
            self.sample_user, 
            "Test message",
            "IT"
        )
        
        # Should return None, None on exception
        self.assertIsNone(conversation_id)
        self.assertIsNone(conversation)
    
    async def test_update_conversation_analysis_success(self):
        """Test successful conversation analysis update"""
        conversation_id = str(ObjectId())
        mock_result = MagicMock()
        mock_result.modified_count = 1
        
        self.mock_db.conversations.update_one = AsyncMock(return_value=mock_result)
        
        result = await self.db_service.update_conversation_analysis(
            conversation_id, 
            MessageRole.Handler
        )
        
        self.assertTrue(result)
        self.mock_db.conversations.update_one.assert_called_once()
    
    async def test_update_conversation_analysis_invalid_id(self):
        """Test update with invalid conversation ID"""
        result = await self.db_service.update_conversation_analysis(
            "invalid_id", 
            MessageRole.Handler
        )
        
        self.assertFalse(result)
    
    async def test_update_conversation_analysis_no_modification(self):
        """Test update when no document is modified"""
        conversation_id = str(ObjectId())
        mock_result = MagicMock()
        mock_result.modified_count = 0
        
        self.mock_db.conversations.update_one = AsyncMock(return_value=mock_result)
        
        result = await self.db_service.update_conversation_analysis(
            conversation_id, 
            MessageRole.Handler
        )
        
        self.assertTrue(result)  # Returns True even if not modified
    
    async def test_update_conversation_analysis_exception(self):
        """Test exception handling in conversation update"""
        conversation_id = str(ObjectId())
        self.mock_db.conversations.update_one = AsyncMock(
            side_effect=Exception("Update failed")
        )
        
        result = await self.db_service.update_conversation_analysis(
            conversation_id, 
            MessageRole.Handler
        )
        
        self.assertFalse(result)
    
    async def test_log_ticket_success(self):
        """Test successful ticket logging"""
        mock_inserted_id = ObjectId()
        mock_result = MagicMock()
        mock_result.inserted_id = mock_inserted_id
        
        self.mock_db.Ticket_logs.insert_one = AsyncMock(return_value=mock_result)
        
        ticket_data = {
            "Ticket_id": str(ObjectId()),
            "recipient_email": "support@company.com",
            "recipient_category": "IT",
            "Issue": "Laptop issue",
            "Ticket_status": "To_do",
            "user_info": self.sample_user
        }
        
        result = await self.db_service.log_ticket(ticket_data)
        
        self.assertEqual(result, str(mock_inserted_id))
        self.mock_db.Ticket_logs.insert_one.assert_called_once()
    
    async def test_log_ticket_with_string_id(self):
        """Test ticket logging with string Ticket_id"""
        mock_inserted_id = ObjectId()
        mock_result = MagicMock()
        mock_result.inserted_id = mock_inserted_id
        
        self.mock_db.Ticket_logs.insert_one = AsyncMock(return_value=mock_result)
        
        ticket_id_str = "ticket-123@cqai.com"
        ticket_data = {
            "Ticket_id": ticket_id_str,
            "recipient_email": "support@company.com"
        }
        
        await self.db_service.log_ticket(ticket_data)
        
        # Verify the call was made
        call_args = self.mock_db.Ticket_logs.insert_one.call_args[0][0]
        # Ticket_id should remain as string
        self.assertEqual(call_args["Ticket_id"], ticket_id_str)
    
    async def test_log_ticket_exception(self):
        """Test exception handling in ticket logging"""
        self.mock_db.Ticket_logs.insert_one = AsyncMock(
            side_effect=Exception("Insert failed")
        )
        
        ticket_data = {"Ticket_id": str(ObjectId())}
        
        result = await self.db_service.log_ticket(ticket_data)
        
        # Should return None on exception
        self.assertIsNone(result)
    
    async def test_get_ticket_logs_success(self):
        """Test successful ticket logs retrieval"""
        # Mock ticket logs
        mock_logs = [
            {
                "_id": ObjectId(),
                "user_info": {"Employee_ID": "EMP001"},
                "recipient_email": "it@company.com",
                "recipient_category": "IT",
                "Issue": "Laptop issue",
                "Ticket_status": "To_do",
                "created_at": datetime.now()
            },
            {
                "_id": ObjectId(),
                "user_info": {"Employee_ID": "EMP001"},
                "recipient_email": "hr@company.com",
                "recipient_category": "HR",
                "Issue": "Leave query",
                "Ticket_status": "Resolved",
                "created_at": datetime.now()
            }
        ]
        
        # Mock cursor
        mock_cursor = MagicMock()
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.__aiter__.return_value = iter(mock_logs)
        
        self.mock_db.Ticket_logs.find.return_value = mock_cursor
        
        result = await self.db_service.get_ticket_logs("EMP001", "", limit=50)
        
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["recipient_category"], "IT")
        self.assertEqual(result[1]["recipient_category"], "HR")
        
        # Verify query was made correctly
        self.mock_db.Ticket_logs.find.assert_called_once_with(
            {"user_info.Employee_ID": "EMP001"}
        )
    
    async def test_get_ticket_logs_empty_result(self):
        """Test ticket logs retrieval with no results"""
        mock_cursor = MagicMock()
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.__aiter__.return_value = iter([])
        
        self.mock_db.Ticket_logs.find.return_value = mock_cursor
        
        result = await self.db_service.get_ticket_logs("NONEXISTENT_ID", "")
        
        self.assertEqual(len(result), 0)
    
    async def test_get_ticket_logs_exception(self):
        """Test exception handling in ticket logs retrieval"""
        self.mock_db.Ticket_logs.find.side_effect = Exception("Query failed")
        
        result = await self.db_service.get_ticket_logs("EMP001", "")
        
        # Should return None on exception
        self.assertIsNone(result)
    
    async def test_get_ticket_logs_with_custom_limit(self):
        """Test ticket logs retrieval with custom limit"""
        mock_cursor = MagicMock()
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.__aiter__.return_value = iter([])
        
        self.mock_db.Ticket_logs.find.return_value = mock_cursor
        
        await self.db_service.get_ticket_logs("EMP001", "", limit=10)
        
        # Verify limit was applied
        mock_cursor.limit.assert_called_once_with(10)


class TestDatabaseServiceEdgeCases(unittest.IsolatedAsyncioTestCase):
    """Test edge cases and boundary conditions"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_db = MagicMock()
        self.db_service = DatabaseService(self.mock_db)
    
    async def test_create_conversation_with_empty_message(self):
        """Test conversation creation with empty message"""
        mock_inserted_id = ObjectId()
        mock_result = MagicMock()
        mock_result.inserted_id = mock_inserted_id
        
        self.mock_db.conversations.insert_one = AsyncMock(return_value=mock_result)
        
        user = {"Employee_ID": "EMP001", "Name": "Test", "Email": "test@test.com"}
        conversation_id, conversation = await self.db_service.create_conversation(user, "", "IT")
        
        self.assertEqual(conversation["messages"][0]["User_Query"], "")
    
    async def test_get_user_with_special_characters(self):
        """Test user retrieval with special characters in ID"""
        user_doc = {
            "_id": ObjectId(),
            "Employee_ID": "EMP@001#",
            "Name1": "Test User",
            "Email": "test@test.com"
        }
        
        self.mock_db.employee_data.find_one = AsyncMock(return_value=user_doc)
        
        result = await self.db_service.get_user_by_employee_id("EMP@001#")
        
        self.assertIsNotNone(result)
        self.assertEqual(result["Employee_ID"], "EMP@001#")
    
    async def test_update_conversation_with_handler_enum(self):
        """Test conversation update with handler enum"""
        conversation_id = str(ObjectId())
        mock_result = MagicMock()
        mock_result.modified_count = 1
        
        self.mock_db.conversations.update_one = AsyncMock(return_value=mock_result)
        
        result = await self.db_service.update_conversation_analysis(conversation_id, MessageRole.Handler)
        
        self.assertTrue(result)
    
    async def test_log_ticket_with_missing_fields(self):
        """Test ticket logging with minimal data"""
        mock_inserted_id = ObjectId()
        mock_result = MagicMock()
        mock_result.inserted_id = mock_inserted_id
        
        self.mock_db.Ticket_logs.insert_one = AsyncMock(return_value=mock_result)
        
        minimal_ticket_data = {
            "Ticket_id": str(ObjectId())
        }
        
        result = await self.db_service.log_ticket(minimal_ticket_data)
        
        self.assertEqual(result, str(mock_inserted_id))


class TestDatabaseServiceIntegration(unittest.IsolatedAsyncioTestCase):
    """Integration-style tests for workflow scenarios"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.mock_db = MagicMock()
        self.db_service = DatabaseService(self.mock_db)
    
    async def test_full_ticket_workflow(self):
        """Test complete ticket creation workflow"""
        # Step 1: Get user
        user_doc = {
            "_id": ObjectId(),
            "Employee_ID": "EMP001",
            "Name1": "John Doe",
            "Department": "IT",
            "Designation": "Engineer",
            "Email": "john@test.com"
        }
        self.mock_db.employee_data.find_one = AsyncMock(return_value=user_doc)
        user = await self.db_service.get_user_by_employee_id("EMP001")
        
        # Step 2: Create conversation
        conv_id = ObjectId()
        mock_conv_result = MagicMock()
        mock_conv_result.inserted_id = conv_id
        self.mock_db.conversations.insert_one = AsyncMock(return_value=mock_conv_result)
        
        conversation_id, conversation = await self.db_service.create_conversation(
            user, 
            "Need help with laptop",
            "IT"
        )
        
        # Step 3: Update analysis
        mock_update_result = MagicMock()
        mock_update_result.modified_count = 1
        self.mock_db.conversations.update_one = AsyncMock(return_value=mock_update_result)
        
        update_success = await self.db_service.update_conversation_analysis(
            conversation_id, 
            MessageRole.Handler
        )
        
        # Step 4: Log ticket
        mock_log_id = ObjectId()
        mock_log_result = MagicMock()
        mock_log_result.inserted_id = mock_log_id
        self.mock_db.Ticket_logs.insert_one = AsyncMock(return_value=mock_log_result)
        
        log_id = await self.db_service.log_ticket({
            "Ticket_id": "ticket-123@cqai.com",
            "user_info": user,
            "recipient_category": "IT",
            "Ticket_status": "To_do"
        })
        
        # Verify complete workflow
        self.assertIsNotNone(user)
        self.assertIsNotNone(conversation_id)
        self.assertTrue(update_success)
        self.assertIsNotNone(log_id)
    
    async def test_fetch_ticket_status_from_db_success(self):
        """Test fetching ticket status from database"""
        ticket_id = "ticket-123@cqai.com"
        mock_ticket = {
            "Ticket_id": ticket_id,
            "Ticket_status": "In-Progress",
            "Response": "Working on it",
            "updated_at": datetime.now()
        }
        
        self.mock_db.Ticket_logs.find_one = AsyncMock(return_value=mock_ticket)
        
        result = await self.db_service.fetch_ticket_status_from_db(ticket_id)
        
        self.assertIsNotNone(result)
        self.assertEqual(result["Ticket_status"], "In-Progress")
        self.assertEqual(result["Response"], "Working on it")
    
    async def test_fetch_ticket_status_from_db_not_found(self):
        """Test fetching ticket status when ticket doesn't exist"""
        self.mock_db.Ticket_logs.find_one = AsyncMock(return_value=None)
        
        result = await self.db_service.fetch_ticket_status_from_db("nonexistent")
        
        self.assertEqual(result, {})
    
    async def test_get_tickets_raised_success(self):
        """Test getting tickets raised for a handler"""
        handler_id = "HANDLER001"
        handler_user = {
            "_id": ObjectId(),
            "Employee_ID": handler_id,
            "Department": "IT"
        }
        
        mock_tickets = [
            {
                "_id": ObjectId(),
                "Ticket_id": "ticket-1",
                "Issue": "Laptop issue",
                "Ticket_status": "To_do",
                "recipient_category": "IT",
                "created_at": datetime.now()
            }
        ]
        
        self.mock_db.departments.find_one = AsyncMock(return_value=handler_user)
        mock_cursor = MagicMock()
        mock_cursor.sort.return_value = mock_cursor
        mock_cursor.limit.return_value = mock_cursor
        mock_cursor.__aiter__.return_value = iter(mock_tickets)
        self.mock_db.Ticket_logs.find.return_value = mock_cursor
        
        result = await self.db_service.get_tickets_raised(handler_id, limit=50)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["Ticket_id"], "ticket-1")
    
    async def test_get_ticket_info_success(self):
        """Test getting ticket info"""
        ticket_id = "ticket-123@cqai.com"
        mock_ticket = {
            "Ticket_id": ticket_id,
            "Issue": "Test issue",
            "Ticket_status": "To_do"
        }
        
        self.mock_db.Ticket_logs.find_one = AsyncMock(return_value=mock_ticket)
        
        result = await self.db_service.get_ticket_info(ticket_id)
        
        self.assertEqual(result["Ticket_id"], ticket_id)
        self.assertEqual(result["Issue"], "Test issue")
    
    async def test_update_conversation_response_success(self):
        """Test updating conversation with handler response"""
        ticket_id = "ticket-123@cqai.com"
        ticket_log = {
            "Ticket_id": ticket_id,
            "Conv_id": str(ObjectId())
        }
        mock_result = MagicMock()
        mock_result.modified_count = 1
        
        self.mock_db.Ticket_logs.find_one = AsyncMock(return_value=ticket_log)
        self.mock_db.conversations.update_one = AsyncMock(return_value=mock_result)
        
        result = await self.db_service.update_conversation_response(ticket_id, "Response message")
        
        self.assertTrue(result)
    
    async def test_update_ticket_logs_success(self):
        """Test updating ticket logs with status and response"""
        ticket_id = "ticket-123@cqai.com"
        mock_result = MagicMock()
        mock_result.modified_count = 1
        
        self.mock_db.Ticket_logs.update_one = AsyncMock(return_value=mock_result)
        
        result = await self.db_service.update_ticket_logs(ticket_id, "Resolved", "Fixed")
        
        self.assertTrue(result)


if __name__ == '__main__':
    # Run tests with verbosity
    unittest.main(verbosity=2)