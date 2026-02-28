import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Any
import uuid
import requests
import logfire
from config.settings import SMTP_PASSWORD, SMTP_PORT,SMTP_SERVER,SMTP_USERNAME,HF_API_URL,HF_TOKEN
from schemas import ServiceUnavailableError, InternalServerError
class EmailService:
    """
    Service for sending and receiving emails.

    Supports SMTP for outgoing emails and optional IMAP
    for reading ticket replies.
    """
    def __init__(self):
        """
        Initialize email configuration from environment variables.

        Loads SMTP credentials and department handler email mappings.
        """
        self.smtp_server =SMTP_SERVER
        self.smtp_port =SMTP_PORT
        self.username = SMTP_USERNAME
        self.password = SMTP_PASSWORD

        self.is_configured = all([self.smtp_server, self.smtp_port, self.username, self.password])

        if not self.is_configured:
            logfire.warning("EmailService not fully configured — emails will NOT be sent")

        logfire.info("EmailService initialized", smtp_server=self.smtp_server)

    @logfire.instrument("Send issue email")
    async def send_issue_email(self, recipient: str, user_query:str, user_info: Dict[str, Any]) -> str:
        """
        Send a ticket email to the appropriate handler.

        Includes employee details and full conversation history.
        Returns generated Message-ID on success.
        """
        try:
            message_id = f"{uuid.uuid4()}"

            logfire.debug(
                "Preparing email",
                recipient=recipient,
                message_id=message_id,
                employee_id=user_info.get("user_id"),
            )

            conversation_text = user_query
        

            msg = MIMEMultipart()
            msg["Subject"] = f"New Ticket from Employee ID {str(user_info.get('user_id'))}"
            msg["From"] = self.username
            msg["To"] = recipient
            msg["Message-ID"] = message_id

            body =  f"""
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.5;">

<p>Hello,</p>

<p>An employee has reached out with an issue.</p>

<hr>

<h3>EMPLOYEE DETAILS</h3>

<p>
<b>Name:</b> {user_info['name']}<br>
<b>Department:</b> {user_info['department']}<br>
<b>Position:</b> {user_info['position']}<br>
<b>Email:</b> {user_info['email']}
</p>

<hr>

<h3>Employee Issue</h3>

<div style="background:#f5f5f5; padding:10px; border-radius:6px; white-space:pre-wrap;">
{conversation_text}
</div>

<p>
Please contact the employee directly via Erp-Bot.
</p>

<p>
Best regards,<br>
CQAI Internal Assistant
</p>

</body>
</html>
"""
            msg.attach(MIMEText(body, "html"))

            # Send email
            with logfire.span("SMTP send", recipient=recipient, message_id=message_id):
                server = smtplib.SMTP(self.smtp_server, self.smtp_port)
                server.starttls()
                server.login(self.username, self.password)
                server.sendmail(self.username, recipient, msg.as_string())
                server.quit()

            logfire.info("Email sent successfully", message_id=message_id, to=recipient)
            return message_id

        except smtplib.SMTPAuthenticationError as e:
            logfire.error("SMTP authentication failed", exc_info=True)
            
            

        except smtplib.SMTPException as e:
            logfire.error("SMTP error occurred", error=str(e), exc_info=True)
            
        except Exception as e:
            logfire.error("Unexpected error while sending email", error=str(e), exc_info=True)
            

    @logfire.instrument("Fetch ticket status")
    async def predict_status(self, Issue: str, ticket_reply: str) -> str:
        """
        Predict ticket status using a HuggingFace classification API.

        Returns one of: In-Progress, Resolved, or Rejected
        based on issue and handler reply.
        """ 
        API_URL = HF_API_URL
        headers = {"Authorization": f"Bearer {HF_TOKEN}"}
        input_text = f"Employee Issue: {Issue}\nHandler Reply: {ticket_reply}"
        payload = {
            "inputs": input_text,
            "parameters": {"candidate_labels": ["In-Progress", "Resolved", "Rejected"]},
        }

        try:
            with logfire.span("HTTP request to HuggingFace", url=API_URL):
                response = requests.post(API_URL, headers=headers, json=payload)
                response.raise_for_status()

            try:
                result = response.json()
            except Exception as parse_err:
                logfire.error(
                    "Failed to parse HF API response",
                    status_code=response.status_code,
                    text=response.text,
                    error=str(parse_err)
                )
                raise InternalServerError("Failed to parse response. Please try again")

            best = max(result, key=lambda x: x["score"])
            predicted_label = best.get("label")
            
            logfire.info("Predicted ticket status", status=predicted_label)
            return predicted_label

        except requests.exceptions.RequestException as e:
            logfire.error("HTTP error in fetch_status", error=str(e))
            raise ServiceUnavailableError("Ticket status prediction service is unavailable. Please try again later")

        except Exception as e:
            logfire.error("Unexpected error in fetch_status", error=str(e), exc_info=True)
            raise InternalServerError("An error occurred while predicting ticket status")

    @logfire.instrument("Send response email")
    async def send_response_email(
        self,
        ticket_details: Dict[str, Any],
        handler_reply: str
    ) -> bool:
        """
        Send handler response email to the employee.

        Includes ticket details and latest resolution update.
        Returns True on successful delivery.
        """
        try:
            # Employee personal email (from ticket logs)
            employee_email = ticket_details["user_info"]["email"]
            subject = f"Update on Your Ticket #{ticket_details.get('ticket_id')}"
            # Build SMTP message
            msg = MIMEMultipart()
            msg["From"] = self.username
            msg["To"] = employee_email
            msg["Subject"] = subject
            
            body = f"""
            <html>
            <body style="font-family: Arial, sans-serif;">
            <p>Hello {ticket_details['user_info']['name']},</p>

            <p>We have an update on your ticket.</p>

            <hr>

            <p>
            <b>Ticket ID:</b> {ticket_details.get('_id')}<br>
            <b>Your Issue:</b> {ticket_details.get('issue')}<br>
            <b>Recipient:</b> {ticket_details.get('recipient_category')}<br>
            
            </p>

            <hr>

            <p><b>Recipient Response:</b></p>

            <p>{handler_reply}</p>

            <p>
            If you need more help, you can follow up through Erp Bot.
            </p>

            <p>
            Best regards,<br>
            CQAI Internal Support Team
            </p>

            </body>
            </html>
            """
            msg.attach(MIMEText(body, "html"))

            logfire.debug(
                "Preparing employee response email",
                ticket_id=ticket_details.get("ticket_id"),
                employee_email=employee_email,
                )

            #Send email via SMTP
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.username, self.password)
                server.sendmail(self.username, employee_email, msg.as_string())

            logfire.info("Response email sent successfully", employee_email=employee_email)
            return True

        except Exception as e:
            logfire.error("Error sending response email", error=str(e))
            return False
        
    def is_email_configured(self) -> bool:
        """
        Check whether SMTP configuration is complete.

        Returns True if all required credentials are present.
        """
        return self.is_configured