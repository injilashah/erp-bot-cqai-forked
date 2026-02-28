import unittest
from unittest.mock import AsyncMock, MagicMock, patch, mock_open
import smtplib
import imaplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import email
import sys
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)
from src.services.email_service import EmailService


class TestEmailServiceInit(unittest.TestCase):
    """Test EmailService initialization"""
    
    @patch.dict(os.environ, {
        'SMTP_SERVER': 'smtp.test.com',
        'SMTP_PORT': '587',
        'SMTP_USERNAME': 'test@test.com',
        'SMTP_PASSWORD': 'password123',
        'HR_EMAIL': 'hr@test.com',
        'IT_EMAIL': 'it@test.com',
        'FACILITIES_EMAIL': 'facilities@test.com',
        'ADMIN_EMAIL': 'admin@test.com',
        'MEDIA_AND_COMMUNICATION_EMAIL': 'media@test.com',
        'COI_EMAIL': 'coi@test.com',
        'TRAININGS_EMAIL': 'trainings@test.com'
    })
    def test_initialization_with_full_config(self):
        """Test initialization with all environment variables set"""
        service = EmailService()
        
        self.assertEqual(service.smtp_server, 'smtp.test.com')
        self.assertEqual(service.smtp_port, 587)
        self.assertEqual(service.username, 'test@test.com')
        self.assertEqual(service.password, 'password123')
        self.assertTrue(service.is_configured)
        
        # Check handlers
        self.assertEqual(service.handlers['HR'], 'hr@test.com')
        self.assertEqual(service.handlers['IT'], 'it@test.com')
        self.assertEqual(service.handlers['Facilities'], 'facilities@test.com')
    
    @patch.dict(os.environ, {
        'SMTP_SERVER': 'smtp.test.com',
        'SMTP_USERNAME': 'test@test.com',
        # Missing SMTP_PASSWORD
    }, clear=True)
    def test_initialization_with_missing_config(self):
        """Test initialization with missing environment variables"""
        service = EmailService()
        
        self.assertFalse(service.is_configured)
    
    @patch.dict(os.environ, {}, clear=True)
    def test_initialization_with_no_config(self):
        """Test initialization with no environment variables"""
        service = EmailService()
        
        self.assertIsNone(service.smtp_server)
        self.assertIsNone(service.username)
        self.assertFalse(service.is_configured)


class TestEmailServiceMethods(unittest.IsolatedAsyncioTestCase):
    """Test EmailService methods"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.env_vars = {
            'SMTP_SERVER': 'smtp.test.com',
            'SMTP_PORT': '587',
            'SMTP_USERNAME': 'test@test.com',
            'SMTP_PASSWORD': 'password123',
            'HR_EMAIL': 'hr@test.com',
            'IT_EMAIL': 'it@test.com',
            'FACILITIES_EMAIL': 'facilities@test.com',
            'ADMIN_EMAIL': 'admin@test.com',
            'MEDIA_AND_COMMUNICATION_EMAIL': 'media@test.com',
            'COI_EMAIL': 'coi@test.com',
            'TRAININGS_EMAIL': 'trainings@test.com'
        }
        
        self.user_info = {
            'Employee_ID': 'EMP001',
            'Name': 'John Doe',
            'Department': 'Engineering',
            'Designation': 'Software Engineer',
            'Email': 'john.doe@company.com'
        }
        
        self.messages = [
            {'role': 'user', 'User_Query': 'My laptop is not working'},
            {'role': 'assistant', 'User_Query': 'Can you describe the issue?'},
            {'role': 'user', 'User_Query': 'It won\'t turn on'}
        ]
    
    @patch.dict(os.environ, {
        'SMTP_SERVER': 'smtp.test.com',
        'SMTP_PORT': '587',
        'SMTP_USERNAME': 'test@test.com',
        'SMTP_PASSWORD': 'password123',
        'IT_EMAIL': 'it@test.com'
    })
    @patch('app.services.email_service.smtplib.SMTP')
    async def test_send_issue_email_success(self, mock_smtp):
        """Test successful email sending"""
        # Mock SMTP server
        mock_server = MagicMock()
        mock_smtp.return_value = mock_server
        
        service = EmailService()
        result = await service.send_issue_email('IT', self.messages, self.user_info)
        
        # Verify SMTP calls
        mock_smtp.assert_called_once_with('smtp.test.com', 587)
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once_with('test@test.com', 'password123')
        mock_server.sendmail.assert_called_once()
        mock_server.quit.assert_called_once()
        
        # Verify message ID format
        self.assertIsNotNone(result)
        self.assertTrue(result.startswith('<ticket-'))
        self.assertTrue(result.endswith('@cqai.com>'))
    
    @patch.dict(os.environ, {
        'SMTP_SERVER': 'smtp.test.com',
        'SMTP_PORT': '587',
        'SMTP_USERNAME': 'test@test.com',
        'SMTP_PASSWORD': 'password123',
        'HR_EMAIL': 'hr@test.com'
    })
    @patch('app.services.email_service.smtplib.SMTP')
    async def test_send_issue_email_auth_failure(self, mock_smtp):
        """Test email sending with authentication failure"""
        mock_server = MagicMock()
        mock_server.login.side_effect = smtplib.SMTPAuthenticationError(535, 'Authentication failed')
        mock_smtp.return_value = mock_server
        
        service = EmailService()
        result = await service.send_issue_email('HR', self.messages, self.user_info)
        
        self.assertIsNone(result)
    
    @patch.dict(os.environ, {
        'SMTP_SERVER': 'smtp.test.com',
        'SMTP_PORT': '587',
        'SMTP_USERNAME': 'test@test.com',
        'SMTP_PASSWORD': 'password123',
        'FACILITIES_EMAIL': 'facilities@test.com'
    })
    @patch('app.services.email_service.smtplib.SMTP')
    async def test_send_issue_email_smtp_exception(self, mock_smtp):
        """Test email sending with SMTP exception"""
        mock_server = MagicMock()
        mock_server.sendmail.side_effect = smtplib.SMTPException('SMTP error')
        mock_smtp.return_value = mock_server
        
        service = EmailService()
        result = await service.send_issue_email('Facilities', self.messages, self.user_info)
        
        self.assertIsNone(result)
    
    @patch.dict(os.environ, {
        'SMTP_SERVER': 'smtp.test.com',
        'SMTP_PORT': '587',
        'SMTP_USERNAME': 'test@test.com',
        'SMTP_PASSWORD': 'password123',
        'ADMIN_EMAIL': 'admin@test.com'
    })
    @patch('app.services.email_service.smtplib.SMTP')
    async def test_send_issue_email_general_exception(self, mock_smtp):
        """Test email sending with general exception"""
        mock_smtp.side_effect = Exception('Connection failed')
        
        service = EmailService()
        result = await service.send_issue_email('IT', self.messages, self.user_info)
        
        self.assertIsNone(result)
    
    @patch.dict(os.environ, {
        'SMTP_SERVER': 'smtp.test.com',
        'SMTP_PORT': '587',
        'SMTP_USERNAME': 'test@test.com',
        'SMTP_PASSWORD': 'password123',
        'ADMIN_EMAIL': 'admin@test.com'
    })
    @patch('app.services.email_service.smtplib.SMTP')
    async def test_send_issue_email_unknown_handler(self, mock_smtp):
        """Test email sending with unknown handler (should default to Admin)"""
        mock_server = MagicMock()
        mock_smtp.return_value = mock_server
        
        service = EmailService()
        result = await service.send_issue_email('UnknownDept', self.messages, self.user_info)
        
        # Should call sendmail with admin email
        call_args = mock_server.sendmail.call_args
        self.assertIn('admin@test.com', call_args[0])
    
    @patch.dict(os.environ, {
        'HR_EMAIL': 'hr@test.com',
        'IT_EMAIL': 'it@test.com',
        'ADMIN_EMAIL': 'admin@test.com'
    })
    def test_get_handler_email_known_category(self):
        """Test getting handler email for known category"""
        service = EmailService()
        
        self.assertEqual(service.get_handler_email('HR'), 'hr@test.com')
        self.assertEqual(service.get_handler_email('IT'), 'it@test.com')
    
    @patch.dict(os.environ, {
        'ADMIN_EMAIL': 'admin@test.com'
    })
    def test_get_handler_email_unknown_category(self):
        """Test getting handler email for unknown category"""
        service = EmailService()
        
        self.assertEqual(service.get_handler_email('UnknownDept'), 'admin@test.com')
    
    @patch.dict(os.environ, {
        'SMTP_SERVER': 'smtp.test.com',
        'SMTP_PORT': '587',
        'SMTP_USERNAME': 'test@test.com',
        'SMTP_PASSWORD': 'password123'
    })
    def test_is_email_configured_true(self):
        """Test email configuration check when properly configured"""
        service = EmailService()
        
        self.assertTrue(service.is_email_configured())
    
    @patch.dict(os.environ, {}, clear=True)
    def test_is_email_configured_false(self):
        """Test email configuration check when not configured"""
        service = EmailService()
        
        self.assertFalse(service.is_email_configured())


class TestPredictStatus(unittest.IsolatedAsyncioTestCase):
    """Test predict_status method"""
    
    @patch.dict(os.environ, {
        'HF_API_URL': 'https://api.huggingface.co/test',
        'HF_TOKEN': 'test_token'
    })
    @patch('app.services.email_service.requests.post')
    async def test_predict_status_resolved(self, mock_post):
        """Test status prediction returning Resolved"""
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {'label': 'Resolved', 'score': 0.9},
            {'label': 'In-Progress', 'score': 0.1}
        ]
        mock_post.return_value = mock_response
        
        service = EmailService()
        result = await service.predict_status('Issue description', 'Issue has been fixed')
        
        self.assertEqual(result, 'Resolved')
        mock_post.assert_called_once()
    
    @patch.dict(os.environ, {
        'HF_API_URL': 'https://api.huggingface.co/test',
        'HF_TOKEN': 'test_token'
    })
    @patch('app.services.email_service.requests.post')
    async def test_predict_status_in_progress(self, mock_post):
        """Test status prediction returning In-Progress"""
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {'label': 'In-Progress', 'score': 0.8},
            {'label': 'Resolved', 'score': 0.2}
        ]
        mock_post.return_value = mock_response
        
        service = EmailService()
        result = await service.predict_status('Issue description', 'Still working on it')
        
        self.assertEqual(result, 'In-Progress')
    
    @patch.dict(os.environ, {
        'HF_API_URL': 'https://api.huggingface.co/test',
        'HF_TOKEN': 'test_token'
    })
    @patch('app.services.email_service.requests.post')
    async def test_predict_status_exception(self, mock_post):
        """Test exception handling in predict_status"""
        mock_post.side_effect = Exception('API request failed')
        
        service = EmailService()
        result = await service.predict_status('Issue', 'Test message')
        
        self.assertIsNone(result)
    
    @patch.dict(os.environ, {
        'HF_API_URL': 'https://api.huggingface.co/test',
        'HF_TOKEN': 'test_token'
    })
    @patch('app.services.email_service.requests.post')
    async def test_predict_status_api_call_parameters(self, mock_post):
        """Test that API is called with correct parameters"""
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {'label': 'Resolved', 'score': 0.9},
            {'label': 'In-Progress', 'score': 0.1}
        ]
        mock_post.return_value = mock_response
        
        service = EmailService()
        test_issue = 'Laptop not working'
        test_reply = 'Issue is resolved'
        await service.predict_status(test_issue, test_reply)
        
        # Verify API call
        call_args = mock_post.call_args
        self.assertEqual(call_args[0][0], 'https://api.huggingface.co/test')
        
        # Check request payload
        json_data = call_args[1]['json']
        self.assertIn('Employee Issue:', json_data['inputs'])
        self.assertIn('Handler Reply:', json_data['inputs'])
        self.assertIn('In-Progress', json_data['parameters']['candidate_labels'])
        self.assertIn('Resolved', json_data['parameters']['candidate_labels'])
        self.assertIn('Rejected', json_data['parameters']['candidate_labels'])
    
    @patch.dict(os.environ, {
        'HF_API_URL': 'https://api.huggingface.co/test',
        'HF_TOKEN': 'test_token'
    })
    @patch('app.services.email_service.requests.post')
    async def test_predict_status_parse_error(self, mock_post):
        """Test handling of JSON parse errors"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = 'Invalid JSON'
        mock_response.json.side_effect = Exception('Parse error')
        mock_post.return_value = mock_response
        
        service = EmailService()
        result = await service.predict_status('Issue', 'Reply')
        
        self.assertIsNone(result)


class TestEmailServiceEdgeCases(unittest.IsolatedAsyncioTestCase):
    """Test edge cases and special scenarios"""
    
    @patch.dict(os.environ, {
        'SMTP_SERVER': 'smtp.test.com',
        'SMTP_PORT': '587',
        'SMTP_USERNAME': 'test@test.com',
        'SMTP_PASSWORD': 'password123',
        'IT_EMAIL': 'it@test.com'
    })
    @patch('app.services.email_service.smtplib.SMTP')
    async def test_send_email_with_empty_messages(self, mock_smtp):
        """Test sending email with empty messages list"""
        mock_server = MagicMock()
        mock_smtp.return_value = mock_server
        
        service = EmailService()
        result = await service.send_issue_email('IT', [], self.user_info)
        
        self.assertIsNotNone(result)
    
    @patch.dict(os.environ, {
        'SMTP_SERVER': 'smtp.test.com',
        'SMTP_PORT': '587',
        'SMTP_USERNAME': 'test@test.com',
        'SMTP_PASSWORD': 'password123'
    })
    @patch('app.services.email_service.smtplib.SMTP')
    async def test_send_response_email_success(self, mock_smtp):
        """Test sending response email to employee"""
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server
        
        service = EmailService()
        ticket_details = {
            'Ticket_id': 'ticket-123@cqai.com',
            'recipient_category': 'IT',
            'Issue': 'Laptop issue',
            'user_info': {
                'Name': 'John Doe',
                'Email': 'john@company.com'
            }
        }
        
        result = await service.send_response_email(ticket_details, 'Issue resolved')
        
        self.assertTrue(result)
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once()
        mock_server.sendmail.assert_called_once()
    
    @patch.dict(os.environ, {
        'SMTP_SERVER': 'smtp.test.com',
        'SMTP_PORT': '587',
        'SMTP_USERNAME': 'test@test.com',
        'SMTP_PASSWORD': 'password123'
    })
    @patch('app.services.email_service.smtplib.SMTP')
    async def test_send_response_email_exception(self, mock_smtp):
        """Test exception handling in send_response_email"""
        mock_smtp.side_effect = Exception('Connection failed')
        
        service = EmailService()
        ticket_details = {
            'Ticket_id': 'ticket-123',
            'user_info': {'Name': 'John', 'Email': 'john@company.com'}
        }
        
        result = await service.send_response_email(ticket_details, 'Reply')
        
        self.assertFalse(result)
    
    def setUp(self):
        """Set up for edge case tests"""
        self.user_info = {
            'Employee_ID': 'EMP001',
            'Name': 'John Doe',
            'Department': 'Engineering',
            'Designation': 'Software Engineer',
            'Email': 'john.doe@company.com'
        }


if __name__ == '__main__':
    unittest.main(verbosity=2)