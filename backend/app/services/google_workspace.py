"""
Google Workspace Integration - Real artifact creation
Provides tools for creating Google Sheets, Docs, Calendar events, and sending Gmail.

Uses OAuth2 with stored refresh token for the shared account:
  aiagent.fit.dnu@gmail.com

Setup:
  1. Go to console.cloud.google.com → Create project → Enable APIs:
     - Google Sheets API, Google Docs API, Google Calendar API, Gmail API
  2. Create OAuth2 credentials (Desktop app type)
  3. Download client_secret.json → place in backend/credentials/
  4. Run: python -m app.services.google_workspace --setup
  5. Authorize in browser → token.json is saved automatically
"""
import os
import json
import logging
import base64
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

# Scopes needed for all Google Workspace features
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/documents',
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/drive.file',
]

# Paths for credentials
CREDENTIALS_DIR = Path(__file__).parent.parent.parent / "credentials"
CLIENT_SECRET_FILE = CREDENTIALS_DIR / "client_secret.json"
TOKEN_FILE = CREDENTIALS_DIR / "token.json"

# Shared account email
SHARED_EMAIL = "aiagent.fit.dnu@gmail.com"


class GoogleWorkspaceService:
    """Service for interacting with Google Workspace APIs"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._creds: Optional[Credentials] = None
        self._sheets_service = None
        self._docs_service = None
        self._calendar_service = None
        self._gmail_service = None
        self._drive_service = None
    
    def _get_credentials(self) -> Optional[Credentials]:
        """Get valid credentials, refreshing if needed"""
        if self._creds and self._creds.valid:
            return self._creds
        
        # Try to load saved token
        if TOKEN_FILE.exists():
            try:
                self._creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
            except Exception as e:
                logger.warning(f"Failed to load token: {e}")
                self._creds = None
        
        # Refresh if expired
        if self._creds and self._creds.expired and self._creds.refresh_token:
            try:
                self._creds.refresh(Request())
                # Save refreshed token
                self._save_token()
                logger.info("✅ Google credentials refreshed")
            except Exception as e:
                logger.error(f"Failed to refresh credentials: {e}")
                self._creds = None
        
        if not self._creds or not self._creds.valid:
            logger.warning("⚠️ No valid Google credentials. Run setup first.")
            return None
        
        return self._creds
    
    def _save_token(self):
        """Save credentials to token file"""
        CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)
        with open(TOKEN_FILE, 'w') as f:
            f.write(self._creds.to_json())
    
    def is_configured(self) -> bool:
        """Check if Google Workspace is properly configured"""
        return self._get_credentials() is not None
    
    # ──────────────────────────────────────────────────────────────
    # SERVICE BUILDERS
    # ──────────────────────────────────────────────────────────────
    
    def _get_sheets_service(self):
        if not self._sheets_service:
            creds = self._get_credentials()
            if creds:
                self._sheets_service = build('sheets', 'v4', credentials=creds)
        return self._sheets_service
    
    def _get_docs_service(self):
        if not self._docs_service:
            creds = self._get_credentials()
            if creds:
                self._docs_service = build('docs', 'v1', credentials=creds)
        return self._docs_service
    
    def _get_calendar_service(self):
        if not self._calendar_service:
            creds = self._get_credentials()
            if creds:
                self._calendar_service = build('calendar', 'v3', credentials=creds)
        return self._calendar_service
    
    def _get_gmail_service(self):
        if not self._gmail_service:
            creds = self._get_credentials()
            if creds:
                self._gmail_service = build('gmail', 'v1', credentials=creds)
        return self._gmail_service

    def _get_drive_service(self):
        if not self._drive_service:
            creds = self._get_credentials()
            if creds:
                self._drive_service = build('drive', 'v3', credentials=creds)
        return self._drive_service
    
    def _share_public(self, file_id: str, role: str = 'writer'):
        """Share a file publicly - anyone with link can edit"""
        drive = self._get_drive_service()
        if not drive:
            logger.warning("Cannot share: Drive service not available")
            return
        try:
            drive.permissions().create(
                fileId=file_id,
                body={
                    'type': 'anyone',
                    'role': role,
                },
                fields='id'
            ).execute()
            logger.info(f"🔗 Shared file {file_id} publicly (role={role})")
        except HttpError as e:
            logger.warning(f"Failed to share file: {e}")
    
    # ──────────────────────────────────────────────────────────────
    # GOOGLE SHEETS
    # ──────────────────────────────────────────────────────────────
    
    def create_spreadsheet(
        self,
        title: str,
        headers: List[str],
        data: Optional[List[List[Any]]] = None,
        sheet_name: str = "Sheet1"
    ) -> Dict:
        """
        Create a new Google Spreadsheet with headers and optional data.
        
        Args:
            title: Spreadsheet title
            headers: List of column headers
            data: Optional list of rows (each row is a list of values)
            sheet_name: Name of the first sheet
            
        Returns:
            Dict with spreadsheet_id, url, title
        """
        service = self._get_sheets_service()
        if not service:
            return {"error": "Google Sheets not configured. Run setup first."}
        
        try:
            # Create spreadsheet
            spreadsheet_body = {
                'properties': {'title': title},
                'sheets': [{
                    'properties': {
                        'title': sheet_name,
                        'gridProperties': {
                            'frozenRowCount': 1  # Freeze header row
                        }
                    }
                }]
            }
            
            spreadsheet = service.spreadsheets().create(
                body=spreadsheet_body
            ).execute()
            
            spreadsheet_id = spreadsheet['spreadsheetId']
            url = spreadsheet['spreadsheetUrl']
            
            # Get actual sheetId (not always 0)
            actual_sheet_id = spreadsheet['sheets'][0]['properties']['sheetId']
            
            # Add headers and data
            values = [headers]
            if data:
                values.extend(data)
            
            service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range=f'{sheet_name}!A1',
                valueInputOption='RAW',
                body={'values': values}
            ).execute()
            
            # Format header row (bold, colored background)
            requests = [
                {
                    'repeatCell': {
                        'range': {
                            'sheetId': actual_sheet_id,
                            'startRowIndex': 0,
                            'endRowIndex': 1
                        },
                        'cell': {
                            'userEnteredFormat': {
                                'backgroundColor': {'red': 0.2, 'green': 0.4, 'blue': 0.8},
                                'textFormat': {
                                    'bold': True,
                                    'foregroundColor': {'red': 1, 'green': 1, 'blue': 1}
                                },
                                'horizontalAlignment': 'CENTER'
                            }
                        },
                        'fields': 'userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)'
                    }
                },
                {
                    'autoResizeDimensions': {
                        'dimensions': {
                            'sheetId': actual_sheet_id,
                            'dimension': 'COLUMNS',
                            'startIndex': 0,
                            'endIndex': len(headers)
                        }
                    }
                }
            ]
            
            service.spreadsheets().batchUpdate(
                spreadsheetId=spreadsheet_id,
                body={'requests': requests}
            ).execute()
            
            # Share publicly - anyone with link can edit
            self._share_public(spreadsheet_id)
            
            logger.info(f"📊 Created Google Sheet: {title} → {url}")
            
            return {
                "spreadsheet_id": spreadsheet_id,
                "url": url,
                "title": title,
                "sheet_name": sheet_name,
                "rows": len(values),
                "columns": len(headers)
            }
            
        except HttpError as e:
            logger.error(f"Google Sheets error: {e}")
            return {"error": f"Failed to create spreadsheet: {str(e)}"}
    
    # ──────────────────────────────────────────────────────────────
    # GOOGLE DOCS
    # ──────────────────────────────────────────────────────────────
    
    def create_document(
        self,
        title: str,
        content: str,
        template_type: Optional[str] = None
    ) -> Dict:
        """
        Create a new Google Doc with formatted content.
        
        Args:
            title: Document title
            content: Document content (supports markdown-like formatting)
            template_type: Optional template: "don_xin_phep", "bien_ban_hop", "bao_cao", "general"
            
        Returns:
            Dict with document_id, url, title
        """
        service = self._get_docs_service()
        if not service:
            return {"error": "Google Docs not configured. Run setup first."}
        
        try:
            # Create empty doc
            doc = service.documents().create(body={'title': title}).execute()
            doc_id = doc['documentId']
            url = f"https://docs.google.com/document/d/{doc_id}/edit"
            
            # Build formatted content
            formatted_content = content
            if template_type:
                formatted_content = self._apply_template(template_type, title, content)
            
            # Insert content into the document
            requests = self._build_doc_requests(formatted_content)
            
            if requests:
                service.documents().batchUpdate(
                    documentId=doc_id,
                    body={'requests': requests}
                ).execute()
            
            # Share publicly - anyone with link can edit
            self._share_public(doc_id)
            
            logger.info(f"📝 Created Google Doc: {title} → {url}")
            
            return {
                "document_id": doc_id,
                "url": url,
                "title": title,
                "template": template_type or "general"
            }
            
        except HttpError as e:
            logger.error(f"Google Docs error: {e}")
            return {"error": f"Failed to create document: {str(e)}"}
    
    def _apply_template(self, template_type: str, title: str, content: str) -> str:
        """Apply a document template"""
        today = datetime.now().strftime("%d/%m/%Y")
        
        templates = {
            "don_xin_phep": f"""CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM
Độc lập - Tự do - Hạnh phúc
---

ĐƠN XIN PHÉP

Kính gửi: Ban Giám hiệu / Cố vấn học tập

Ngày: {today}

{content}

Kính mong quý Thầy/Cô xem xét và chấp thuận.

Trân trọng,
[Sinh viên]""",

            "bien_ban_hop": f"""BIÊN BẢN HỌP

Ngày: {today}
Chủ đề: {title}

1. THÀNH PHẦN THAM DỰ:
{content}

2. NỘI DUNG CUỘC HỌP:
[Nội dung thảo luận]

3. KẾT LUẬN VÀ PHÂN CÔNG:
[Kết luận]

Thư ký                          Chủ trì
[Tên]                           [Tên]""",

            "bao_cao": f"""BÁO CÁO

Chủ đề: {title}
Ngày: {today}

{content}

---
Người lập báo cáo: [Tên]""",
        }
        
        return templates.get(template_type, content)
    
    def _build_doc_requests(self, content: str) -> List[Dict]:
        """Build Docs API requests from text content"""
        requests = []
        
        # Split content into lines and process
        lines = content.split('\n')
        index = 1  # Start after the implicit empty paragraph
        
        for line in lines:
            text = line + '\n'
            
            # Insert text
            requests.append({
                'insertText': {
                    'location': {'index': index},
                    'text': text
                }
            })
            
            # Apply heading style for lines starting with specific patterns
            end_index = index + len(text)
            
            if line.startswith('# ') or line.isupper() and len(line) > 3:
                requests.append({
                    'updateParagraphStyle': {
                        'range': {'startIndex': index, 'endIndex': end_index},
                        'paragraphStyle': {'namedStyleType': 'HEADING_1'},
                        'fields': 'namedStyleType'
                    }
                })
            elif line.startswith('## '):
                requests.append({
                    'updateParagraphStyle': {
                        'range': {'startIndex': index, 'endIndex': end_index},
                        'paragraphStyle': {'namedStyleType': 'HEADING_2'},
                        'fields': 'namedStyleType'
                    }
                })
            elif line.startswith('### '):
                requests.append({
                    'updateParagraphStyle': {
                        'range': {'startIndex': index, 'endIndex': end_index},
                        'paragraphStyle': {'namedStyleType': 'HEADING_3'},
                        'fields': 'namedStyleType'
                    }
                })
            
            index = end_index
        
        return requests
    
    # ──────────────────────────────────────────────────────────────
    # GOOGLE CALENDAR
    # ──────────────────────────────────────────────────────────────
    
    def create_event(
        self,
        title: str,
        start_time: str,
        end_time: Optional[str] = None,
        description: Optional[str] = None,
        location: Optional[str] = None,
        attendees: Optional[List[str]] = None,
        reminder_minutes: int = 30,
        recurrence: Optional[str] = None,
        all_day: bool = False
    ) -> Dict:
        """
        Create a Google Calendar event.
        
        Args:
            title: Event title
            start_time: ISO format datetime (e.g. "2026-02-20T09:00:00")
            end_time: ISO format datetime (defaults to start + 1 hour)
            description: Event description
            location: Location
            attendees: List of email addresses
            reminder_minutes: Minutes before to send reminder
            recurrence: RRULE string, e.g. "RRULE:FREQ=WEEKLY;COUNT=10"
            all_day: If True, create all-day event (use date format "2026-02-20")
            
        Returns:
            Dict with event_id, url, title, start, end
        """
        service = self._get_calendar_service()
        if not service:
            return {"error": "Google Calendar not configured. Run setup first."}
        
        try:
            # Build event body
            event = {
                'summary': title,
                'description': description or '',
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'popup', 'minutes': reminder_minutes},
                    ]
                }
            }
            
            if all_day:
                event['start'] = {'date': start_time[:10]}
                if end_time:
                    event['end'] = {'date': end_time[:10]}
                else:
                    event['end'] = {'date': start_time[:10]}
            else:
                event['start'] = {
                    'dateTime': start_time,
                    'timeZone': 'Asia/Ho_Chi_Minh'
                }
                if end_time:
                    event['end'] = {
                        'dateTime': end_time,
                        'timeZone': 'Asia/Ho_Chi_Minh'
                    }
                else:
                    # Default 1 hour duration
                    from dateutil.parser import parse
                    start_dt = parse(start_time)
                    end_dt = start_dt + timedelta(hours=1)
                    event['end'] = {
                        'dateTime': end_dt.isoformat(),
                        'timeZone': 'Asia/Ho_Chi_Minh'
                    }
            
            if location:
                event['location'] = location
            
            if attendees:
                event['attendees'] = [{'email': email} for email in attendees]
            
            if recurrence:
                event['recurrence'] = [recurrence]
            
            created_event = service.events().insert(
                calendarId='primary',
                body=event,
                sendUpdates='all' if attendees else 'none'
            ).execute()
            
            event_url = created_event.get('htmlLink', '')
            
            logger.info(f"📅 Created Calendar event: {title} → {event_url}")
            
            return {
                "event_id": created_event['id'],
                "url": event_url,
                "title": title,
                "start": start_time,
                "end": end_time or "auto",
                "reminder": f"{reminder_minutes} phút trước",
                "recurrence": recurrence,
                "attendees": attendees or []
            }
            
        except HttpError as e:
            logger.error(f"Google Calendar error: {e}")
            return {"error": f"Failed to create event: {str(e)}"}
    
    def create_study_schedule(
        self,
        subject: str,
        start_date: str,
        num_days: int = 14,
        hours_per_day: int = 2,
        start_hour: int = 19,
        reminder_minutes: int = 30
    ) -> Dict:
        """
        Create a study schedule with multiple calendar events.
        
        Args:
            subject: Subject to study
            start_date: Start date "YYYY-MM-DD"
            num_days: Number of days
            hours_per_day: Hours per session
            start_hour: Hour to start studying (24h format)
            reminder_minutes: Reminder before each session
            
        Returns:
            Dict with list of created events
        """
        service = self._get_calendar_service()
        if not service:
            return {"error": "Google Calendar not configured. Run setup first."}
        
        try:
            from dateutil.parser import parse
            start = parse(start_date)
            events_created = []
            
            for day in range(num_days):
                event_date = start + timedelta(days=day)
                # Skip weekends optionally
                day_name = event_date.strftime("%A")
                
                start_time = event_date.replace(hour=start_hour, minute=0, second=0)
                end_time = start_time + timedelta(hours=hours_per_day)
                
                event = {
                    'summary': f"📚 Ôn thi {subject} - Ngày {day + 1}/{num_days}",
                    'description': f"Buổi ôn tập {subject}\nNgày {day + 1}/{num_days}\n\nHãy tập trung và cố gắng! 💪",
                    'start': {
                        'dateTime': start_time.isoformat(),
                        'timeZone': 'Asia/Ho_Chi_Minh'
                    },
                    'end': {
                        'dateTime': end_time.isoformat(),
                        'timeZone': 'Asia/Ho_Chi_Minh'
                    },
                    'reminders': {
                        'useDefault': False,
                        'overrides': [
                            {'method': 'popup', 'minutes': reminder_minutes},
                        ]
                    },
                    'colorId': '9'  # Blueberry color
                }
                
                created = service.events().insert(
                    calendarId='primary',
                    body=event
                ).execute()
                
                events_created.append({
                    "event_id": created['id'],
                    "date": event_date.strftime("%Y-%m-%d"),
                    "day": day_name,
                    "time": f"{start_hour}:00 - {start_hour + hours_per_day}:00"
                })
            
            logger.info(f"📅 Created study schedule: {subject} ({num_days} sessions)")
            
            return {
                "subject": subject,
                "total_sessions": len(events_created),
                "total_hours": len(events_created) * hours_per_day,
                "schedule": events_created,
                "message": f"Đã tạo lịch ôn thi {subject}: {num_days} buổi, mỗi buổi {hours_per_day}h"
            }
            
        except Exception as e:
            logger.error(f"Study schedule error: {e}")
            return {"error": f"Failed to create study schedule: {str(e)}"}
    
    # ──────────────────────────────────────────────────────────────
    # GMAIL
    # ──────────────────────────────────────────────────────────────
    
    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        cc: Optional[str] = None,
        is_html: bool = False
    ) -> Dict:
        """
        Send an email via Gmail.
        
        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body (text or HTML)
            cc: CC email addresses (comma-separated)
            is_html: If True, body is HTML
            
        Returns:
            Dict with message_id, thread_id
        """
        service = self._get_gmail_service()
        if not service:
            return {"error": "Gmail not configured. Run setup first."}
        
        try:
            message = MIMEMultipart()
            message['to'] = to
            message['subject'] = subject
            message['from'] = SHARED_EMAIL
            
            if cc:
                message['cc'] = cc
            
            if is_html:
                message.attach(MIMEText(body, 'html'))
            else:
                message.attach(MIMEText(body, 'plain'))
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(
                message.as_bytes()
            ).decode('utf-8')
            
            sent = service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            logger.info(f"📧 Email sent to {to}: {subject}")
            
            return {
                "message_id": sent['id'],
                "thread_id": sent.get('threadId', ''),
                "to": to,
                "subject": subject,
                "status": "sent",
                "from": SHARED_EMAIL
            }
            
        except HttpError as e:
            logger.error(f"Gmail error: {e}")
            return {"error": f"Failed to send email: {str(e)}"}
    
    # ──────────────────────────────────────────────────────────────
    # SETUP / AUTH
    # ──────────────────────────────────────────────────────────────
    
    @staticmethod
    def setup_credentials():
        """Interactive setup - run once to authorize the Google account"""
        import json as _json
        
        print("🔐 Google Workspace Setup")
        print("=" * 50)
        
        if not CLIENT_SECRET_FILE.exists():
            print(f"\n❌ Missing: {CLIENT_SECRET_FILE}")
            print("\nSteps:")
            print("1. Go to https://console.cloud.google.com")
            print("2. Create a project (or select existing)")
            print("3. Enable APIs: Sheets, Docs, Calendar, Gmail")
            print("4. Credentials → Create OAuth 2.0 Client ID")
            print("5. Download JSON → Save as:")
            print(f"   {CLIENT_SECRET_FILE}")
            return
        
        print(f"✅ Found client_secret.json")
        
        # Check if it's a "web" type client and convert to "installed" format
        with open(CLIENT_SECRET_FILE, 'r') as f:
            client_data = _json.load(f)
        
        if "web" in client_data and "installed" not in client_data:
            print("⚠️  Detected 'Web application' type OAuth client")
            print("   Converting to 'installed' format for local auth...")
            web_data = client_data["web"]
            installed_data = {
                "installed": {
                    "client_id": web_data["client_id"],
                    "project_id": web_data.get("project_id", ""),
                    "auth_uri": web_data.get("auth_uri", "https://accounts.google.com/o/oauth2/auth"),
                    "token_uri": web_data.get("token_uri", "https://oauth2.googleapis.com/token"),
                    "auth_provider_x509_cert_url": web_data.get("auth_provider_x509_cert_url", "https://www.googleapis.com/oauth2/v1/certs"),
                    "client_secret": web_data["client_secret"],
                    "redirect_uris": ["http://localhost"]
                }
            }
            # Save converted version
            converted_file = CREDENTIALS_DIR / "client_secret_converted.json"
            with open(converted_file, 'w') as f:
                _json.dump(installed_data, f, indent=2)
            secret_file = str(converted_file)
            print("   ✅ Converted successfully")
        else:
            secret_file = str(CLIENT_SECRET_FILE)
        
        print(f"🔑 Authorizing with {len(SCOPES)} scopes...")
        print("   → Browser will open → Login with: aiagent.fit.dnu@gmail.com")
        print("   → Click 'Continue' → 'Allow all permissions'")
        print()
        
        flow = InstalledAppFlow.from_client_secrets_file(secret_file, SCOPES)
        creds = flow.run_local_server(port=8099)
        
        # Save token
        CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)
        with open(TOKEN_FILE, 'w') as f:
            f.write(creds.to_json())
        
        print(f"\n✅ Token saved to: {TOKEN_FILE}")
        print("Google Workspace is ready to use!")


# Global singleton
google_workspace = GoogleWorkspaceService()


# CLI setup
if __name__ == "__main__":
    import sys
    if "--setup" in sys.argv:
        GoogleWorkspaceService.setup_credentials()
    else:
        print("Usage: python -m app.services.google_workspace --setup")
        print(f"\nStatus: {'✅ Configured' if google_workspace.is_configured() else '❌ Not configured'}")
