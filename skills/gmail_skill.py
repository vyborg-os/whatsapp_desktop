"""
Gmail Skill - Automates Gmail operations using the Gmail API.
"""

import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
import base64
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    GMAIL_API_AVAILABLE = True
except ImportError:
    GMAIL_API_AVAILABLE = False

from .base_skill import BaseSkill

logger = logging.getLogger(__name__)

class GmailSkill(BaseSkill):
    """Skill for automating Gmail operations."""
    
    def __init__(self, config):
        super().__init__(config)
        self.service = None
        self.credentials = None
        self.scopes = [
            'https://www.googleapis.com/auth/gmail.readonly',
            'https://www.googleapis.com/auth/gmail.send',
            'https://www.googleapis.com/auth/gmail.modify'
        ]
        
        if GMAIL_API_AVAILABLE:
            self._initialize_gmail_api()
    
    def _initialize_gmail_api(self):
        """Initialize Gmail API connection."""
        try:
            creds_path = self.config.data_dir / "gmail_credentials.json"
            token_path = self.config.data_dir / "gmail_token.json"
            
            creds = None
            if token_path.exists():
                creds = Credentials.from_authorized_user_file(str(token_path), self.scopes)
            
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not creds_path.exists():
                        logger.warning("Gmail credentials file not found. Please set up Gmail API credentials.")
                        return
                    
                    flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), self.scopes)
                    creds = flow.run_local_server(port=0)
                
                # Save credentials for next run
                with open(token_path, 'w') as token:
                    token.write(creds.to_json())
            
            self.service = build('gmail', 'v1', credentials=creds)
            self.credentials = creds
            logger.info("✅ Gmail API initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize Gmail API: {e}")
    
    def is_available(self) -> bool:
        """Check if Gmail API is available."""
        return GMAIL_API_AVAILABLE and self.service is not None
    
    def get_description(self) -> str:
        """Get description of this skill."""
        return "Automates Gmail operations - read emails, send messages, download attachments"
    
    def get_available_actions(self) -> Dict[str, Dict[str, Any]]:
        """Get available Gmail actions."""
        return {
            "read_emails": {
                "description": "Read recent emails",
                "params": ["limit", "query", "unread_only"],
                "required": []
            },
            "send_email": {
                "description": "Send an email",
                "params": ["to", "subject", "body", "attachments"],
                "required": ["to", "subject", "body"]
            },
            "search_emails": {
                "description": "Search emails by query",
                "params": ["query", "limit"],
                "required": ["query"]
            },
            "download_attachments": {
                "description": "Download attachments from emails",
                "params": ["email_id", "save_path"],
                "required": ["email_id"]
            },
            "mark_as_read": {
                "description": "Mark emails as read",
                "params": ["email_ids"],
                "required": ["email_ids"]
            },
            "get_labels": {
                "description": "Get Gmail labels",
                "params": [],
                "required": []
            }
        }
    
    async def execute_action(self, action_name: str, params: Dict[str, Any]) -> str:
        """Execute a Gmail action."""
        if not self.is_available():
            return "❌ Gmail API not available"
        
        if not self._rate_limit_check():
            return "Rate limit exceeded, please wait"
        
        self.log_action(action_name, params)
        
        try:
            if action_name == "read_emails":
                return await self._read_emails(
                    params.get('limit', 10),
                    params.get('query', ''),
                    params.get('unread_only', False)
                )
            
            elif action_name == "send_email":
                return await self._send_email(
                    params['to'],
                    params['subject'],
                    params['body'],
                    params.get('attachments', [])
                )
            
            elif action_name == "search_emails":
                return await self._search_emails(params['query'], params.get('limit', 10))
            
            elif action_name == "download_attachments":
                return await self._download_attachments(
                    params['email_id'],
                    params.get('save_path', str(self.config.downloads_dir / "gmail"))
                )
            
            elif action_name == "mark_as_read":
                return await self._mark_as_read(params['email_ids'])
            
            elif action_name == "get_labels":
                return await self._get_labels()
            
            else:
                return f"Unknown action: {action_name}"
                
        except Exception as e:
            error_msg = f"Gmail action failed: {e}"
            logger.error(error_msg)
            return error_msg
    
    async def _read_emails(self, limit: int, query: str, unread_only: bool) -> str:
        """Read recent emails."""
        try:
            # Build query
            search_query = query
            if unread_only:
                search_query = f"is:unread {search_query}".strip()
            
            # Get message list
            result = self.service.users().messages().list(
                userId='me',
                q=search_query,
                maxResults=limit
            ).execute()
            
            messages = result.get('messages', [])
            if not messages:
                return "📧 No emails found"
            
            # Get email details
            email_summaries = []
            for msg in messages:
                msg_detail = self.service.users().messages().get(
                    userId='me',
                    id=msg['id']
                ).execute()
                
                headers = msg_detail['payload'].get('headers', [])
                subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
                sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
                date = next((h['value'] for h in headers if h['name'] == 'Date'), 'Unknown Date')
                
                # Get snippet
                snippet = msg_detail.get('snippet', '')
                
                email_summaries.append(f"📧 From: {sender}\n   Subject: {subject}\n   Date: {date}\n   Preview: {snippet[:100]}...")
            
            return f"📧 Found {len(email_summaries)} emails:\n\n" + "\n\n".join(email_summaries)
            
        except Exception as e:
            return f"❌ Failed to read emails: {e}"
    
    async def _send_email(self, to: str, subject: str, body: str, attachments: List[str]) -> str:
        """Send an email."""
        try:
            if not self._require_confirmation("send_email", {"to": to, "subject": subject}):
                return "❌ Action requires confirmation"
            
            # Create message
            message = MIMEMultipart()
            message['to'] = to
            message['subject'] = subject
            
            # Add body
            message.attach(MIMEText(body, 'plain'))
            
            # Add attachments
            for file_path in attachments:
                if Path(file_path).exists():
                    with open(file_path, "rb") as attachment:
                        part = MIMEBase('application', 'octet-stream')
                        part.set_payload(attachment.read())
                    
                    encoders.encode_base64(part)
                    part.add_header(
                        'Content-Disposition',
                        f'attachment; filename= {Path(file_path).name}'
                    )
                    message.attach(part)
            
            # Send message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
            send_message = self.service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            return f"✅ Email sent successfully (ID: {send_message['id']})"
            
        except Exception as e:
            return f"❌ Failed to send email: {e}"
    
    async def _search_emails(self, query: str, limit: int) -> str:
        """Search emails by query."""
        try:
            result = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=limit
            ).execute()
            
            messages = result.get('messages', [])
            if not messages:
                return f"🔍 No emails found for query: {query}"
            
            return f"🔍 Found {len(messages)} emails matching '{query}'"
            
        except Exception as e:
            return f"❌ Failed to search emails: {e}"
    
    async def _download_attachments(self, email_id: str, save_path: str) -> str:
        """Download attachments from an email."""
        try:
            save_dir = Path(save_path)
            save_dir.mkdir(parents=True, exist_ok=True)
            
            msg = self.service.users().messages().get(
                userId='me',
                id=email_id
            ).execute()
            
            downloaded_files = []
            
            def extract_attachments(parts):
                for part in parts:
                    if part.get('filename'):
                        attachment_id = part['body'].get('attachmentId')
                        if attachment_id:
                            attachment = self.service.users().messages().attachments().get(
                                userId='me',
                                messageId=email_id,
                                id=attachment_id
                            ).execute()
                            
                            data = base64.urlsafe_b64decode(attachment['data'])
                            file_path = save_dir / part['filename']
                            
                            with open(file_path, 'wb') as f:
                                f.write(data)
                            
                            downloaded_files.append(str(file_path))
                    
                    if 'parts' in part:
                        extract_attachments(part['parts'])
            
            # Extract attachments
            payload = msg['payload']
            if 'parts' in payload:
                extract_attachments(payload['parts'])
            
            if downloaded_files:
                return f"💾 Downloaded {len(downloaded_files)} attachments:\n" + "\n".join(downloaded_files)
            else:
                return "📎 No attachments found in this email"
                
        except Exception as e:
            return f"❌ Failed to download attachments: {e}"
    
    async def _mark_as_read(self, email_ids: List[str]) -> str:
        """Mark emails as read."""
        try:
            for email_id in email_ids:
                self.service.users().messages().modify(
                    userId='me',
                    id=email_id,
                    body={'removeLabelIds': ['UNREAD']}
                ).execute()
            
            return f"✅ Marked {len(email_ids)} emails as read"
            
        except Exception as e:
            return f"❌ Failed to mark emails as read: {e}"
    
    async def _get_labels(self) -> str:
        """Get Gmail labels."""
        try:
            result = self.service.users().labels().list(userId='me').execute()
            labels = result.get('labels', [])
            
            label_names = [label['name'] for label in labels]
            return f"🏷️ Gmail labels:\n" + "\n".join(f"- {name}" for name in label_names)
            
        except Exception as e:
            return f"❌ Failed to get labels: {e}"
