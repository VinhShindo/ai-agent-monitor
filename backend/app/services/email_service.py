import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List, Optional
import smtplib

from app.config import settings

logger = logging.getLogger(__name__)
_executor = ThreadPoolExecutor(max_workers=4)


class EmailService:
    def __init__(self):
        self.host = settings.SMTP_HOST
        self.port = settings.SMTP_PORT
        self.username = settings.SMTP_USERNAME
        self.password = settings.SMTP_PASSWORD
        self.use_tls = settings.SMTP_USE_TLS
        self.mail_from = settings.MAIL_FROM

    def _send_sync(
        self,
        recipients: List[str],
        subject: str,
        body: str,
        html_body: Optional[str] = None,
    ) -> int:
        # Keep only syntactically valid email-like strings.
        valid_recipients = [r.strip() for r in recipients if r and '@' in r]

        # Optional filtering for test addresses, controlled by config.
        if settings.EMAIL_FILTER_TEST_RECIPIENTS:
            real_recipients = [
                r for r in valid_recipients
                if not any(fake in r.lower() for fake in [
                    '.test.', '@test.', 'student.test', 'test.fitdnu', 'test.dnu'
                ])
            ]
        else:
            real_recipients = valid_recipients

        if not real_recipients:
            logger.warning(f"No real email addresses among {len(recipients)} recipients, skipping send")
            return 0

        logger.info(f"Sending to {len(real_recipients)} real addresses (filtered from {len(recipients)} total)")

        # Send individually to avoid exposing all recipients and improve deliverability
        server = smtplib.SMTP(self.host, self.port, timeout=15)
        server.ehlo()
        if self.use_tls:
            server.starttls()
            server.ehlo()  # required after starttls
        if self.username and self.password:
            server.login(self.username, self.password)

        sent_count = 0
        for recipient in real_recipients:
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = self.mail_from or self.username
            message["To"] = recipient
            message.attach(MIMEText(body, "plain", "utf-8"))
            if html_body:
                message.attach(MIMEText(html_body, "html", "utf-8"))
            try:
                server.sendmail(message["From"], [recipient], message.as_string())
                sent_count += 1
            except Exception as e:
                logger.warning(f"Failed to send to {recipient}: {e}")

        server.quit()
        return sent_count

    def send_email(
        self,
        recipients: List[str],
        subject: str,
        body: str,
        html_body: Optional[str] = None,
    ) -> bool:
        if not self.host or not self.username:
            logger.warning("SMTP not configured, skipping email")
            return False
        try:
            sent_count = self._send_sync(recipients, subject, body, html_body)
            if sent_count <= 0:
                logger.warning("Email send skipped or failed for all recipients")
                return False
            logger.info(f"Email sent to {sent_count}/{len(recipients)} recipient(s)")
            return True
        except smtplib.SMTPAuthenticationError:
            logger.error("SMTP AUTH failed — check SMTP_USERNAME/SMTP_PASSWORD in .env")
            return False
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False

    async def send_email_async(
        self,
        recipients: List[str],
        subject: str,
        body: str,
        html_body: Optional[str] = None,
    ) -> bool:
        """Non-blocking async wrapper — runs SMTP in thread pool."""
        if not self.host or not self.username:
            logger.warning("SMTP not configured, skipping email")
            return False
        loop = asyncio.get_event_loop()
        try:
            sent_count = await loop.run_in_executor(
                _executor,
                lambda: self._send_sync(recipients, subject, body, html_body),
            )
            if sent_count <= 0:
                logger.warning("Email async send skipped or failed for all recipients")
                return False
            logger.info(f"Email sent async to {sent_count}/{len(recipients)} recipient(s)")
            return True
        except smtplib.SMTPAuthenticationError:
            logger.error("SMTP AUTH failed — check SMTP_USERNAME/SMTP_PASSWORD in .env")
            return False
        except Exception as e:
            logger.error(f"Failed to send email async: {e}")
            return False

    def test_connection(self) -> dict:
        try:
            s = smtplib.SMTP(self.host, self.port, timeout=15)
            s.ehlo()
            if self.use_tls:
                s.starttls()
                s.ehlo()
            s.login(self.username, self.password)
            s.quit()
            return {"ok": True, "message": f"Kết nối SMTP thành công ({self.username})"}
        except smtplib.SMTPAuthenticationError:
            return {"ok": False, "error": "Xác thực SMTP thất bại — kiểm tra App Password"}
        except Exception as e:
            return {"ok": False, "error": str(e)}


email_service = EmailService()
