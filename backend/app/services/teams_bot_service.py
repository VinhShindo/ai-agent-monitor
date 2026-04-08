"""
Microsoft Teams Bot Integration Service
Provides messaging and collaboration capabilities via MS Teams Bot Framework
"""

import os
import json
import aiohttp
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class TeamsBotService:
    """
    Microsoft Teams Bot service for sending messages and adaptive cards
    
    MS Teams Bot Framework: https://docs.microsoft.com/en-us/microsoftteams/platform/bots/
    """
    
    def __init__(self):
        self.app_id = os.getenv("TEAMS_APP_ID", "")
        self.app_password = os.getenv("TEAMS_APP_PASSWORD", "")
        self.tenant_id = os.getenv("TEAMS_TENANT_ID", "")
        
        self.base_url = "https://smba.trafficmanager.net/amer"
        self.login_url = "https://login.microsoftonline.com"
        
        self._access_token = None
        self._token_expires_at = None
        
        # Check if configured
        self.is_configured = bool(self.app_id and self.app_password and self.tenant_id)
        
        if not self.is_configured:
            logger.warning("MS Teams Bot is not configured. Set TEAMS_APP_ID, TEAMS_APP_PASSWORD, TEAMS_TENANT_ID environment variables.")
    
    async def _get_access_token(self) -> Optional[str]:
        """Get or refresh Bot Framework access token"""
        if not self.is_configured:
            return None
        
        # Check if token is still valid
        if self._access_token and self._token_expires_at:
            if datetime.now().timestamp() < self._token_expires_at:
                return self._access_token
        
        # Request new token
        token_url = f"{self.login_url}/botframework.com/oauth2/v2.0/token"
        data = {
            "grant_type": "client_credentials",
            "client_id": self.app_id,
            "client_secret": self.app_password,
            "scope": "https://api.botframework.com/.default"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(token_url, data=data) as response:
                    if response.status == 200:
                        result = await response.json()
                        self._access_token = result.get("access_token")
                        expires_in = result.get("expires_in", 3600)
                        self._token_expires_at = datetime.now().timestamp() + expires_in - 300  # 5min buffer
                        logger.info("✅ Got MS Teams Bot access token")
                        return self._access_token
                    else:
                        logger.error(f"Failed to get Teams token: {response.status}")
                        return None
        except Exception as e:
            logger.error(f"Error getting Teams token: {e}")
            return None
    
    async def _make_request(self, endpoint: str, method: str = "POST", data: Dict = None) -> Dict:
        """Make authenticated request to Teams Bot API"""
        if not self.is_configured:
            return {
                "success": False,
                "error": "MS Teams Bot is not configured"
            }
        
        token = await self._get_access_token()
        if not token:
            return {
                "success": False,
                "error": "Failed to get access token"
            }
        
        url = f"{self.base_url}/{endpoint}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                if method == "POST":
                    async with session.post(url, headers=headers, json=data) as response:
                        if response.status in [200, 201]:
                            result = await response.json()
                            return {"success": True, "data": result}
                        else:
                            error_text = await response.text()
                            return {"success": False, "error": error_text}
                else:
                    async with session.get(url, headers=headers) as response:
                        if response.status == 200:
                            result = await response.json()
                            return {"success": True, "data": result}
                        else:
                            error_text = await response.text()
                            return {"success": False, "error": error_text}
        except Exception as e:
            logger.error(f"Teams Bot API request failed: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def send_text_message(self, conversation_id: str, message: str) -> Dict:
        """
        Send a text message to a Teams conversation
        
        Args:
            conversation_id: Teams conversation ID
            message: Text message content
            
        Returns:
            Dict with success status and message_id
        """
        if not self.is_configured:
            logger.warning(f"Teams not configured. Would send to {conversation_id}: {message}")
            return {
                "success": False,
                "error": "MS Teams Bot not configured",
                "simulated": True
            }
        
        data = {
            "type": "message",
            "text": message
        }
        
        result = await self._make_request(f"v3/conversations/{conversation_id}/activities", "POST", data)
        
        if result.get("success"):
            logger.info(f"✅ Sent Teams message to {conversation_id}")
            return {
                "success": True,
                "message_id": result.get("data", {}).get("id"),
                "timestamp": datetime.now().isoformat()
            }
        else:
            logger.error(f"❌ Failed to send Teams message: {result.get('error')}")
            return {
                "success": False,
                "error": result.get("error", "Unknown error")
            }
    
    async def send_adaptive_card(self, conversation_id: str, card: Dict) -> Dict:
        """
        Send an Adaptive Card to Teams
        
        Args:
            conversation_id: Teams conversation ID
            card: Adaptive Card JSON
            
        Returns:
            Dict with success status
        """
        if not self.is_configured:
            logger.warning(f"Teams not configured. Would send card to {conversation_id}")
            return {
                "success": False,
                "error": "MS Teams Bot not configured",
                "simulated": True
            }
        
        data = {
            "type": "message",
            "attachments": [
                {
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "content": card
                }
            ]
        }
        
        result = await self._make_request(f"v3/conversations/{conversation_id}/activities", "POST", data)
        
        if result.get("success"):
            logger.info(f"✅ Sent Teams adaptive card to {conversation_id}")
            return {
                "success": True,
                "message_id": result.get("data", {}).get("id"),
                "timestamp": datetime.now().isoformat()
            }
        else:
            logger.error(f"❌ Failed to send Teams card: {result.get('error')}")
            return {
                "success": False,
                "error": result.get("error", "Unknown error")
            }
    
    def create_enrollment_card(self, enrollment_data: Dict) -> Dict:
        """
        Create an Adaptive Card for enrollment confirmation
        
        Args:
            enrollment_data: Dict with student_name, course_code, course_name, term, section, schedule
            
        Returns:
            Adaptive Card JSON
        """
        return {
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "type": "AdaptiveCard",
            "version": "1.4",
            "body": [
                {
                    "type": "TextBlock",
                    "text": "🎉 Xác nhận đăng ký thành công",
                    "weight": "Bolder",
                    "size": "Large",
                    "color": "Good"
                },
                {
                    "type": "FactSet",
                    "facts": [
                        {
                            "title": "Sinh viên:",
                            "value": enrollment_data.get("student_name", "")
                        },
                        {
                            "title": "Môn học:",
                            "value": f"{enrollment_data.get('course_code', '')} - {enrollment_data.get('course_name', '')}"
                        },
                        {
                            "title": "Học kỳ:",
                            "value": enrollment_data.get("term", "")
                        },
                        {
                            "title": "Lớp:",
                            "value": enrollment_data.get("section", "")
                        },
                        {
                            "title": "Lịch học:",
                            "value": enrollment_data.get("schedule", "")
                        }
                    ]
                },
                {
                    "type": "TextBlock",
                    "text": "Vui lòng kiểm tra thông tin trên hệ thống.",
                    "wrap": True,
                    "size": "Small"
                }
            ]
        }
    
    def create_deadline_card(self, deadline_data: Dict) -> Dict:
        """
        Create an Adaptive Card for deadline reminder
        
        Args:
            deadline_data: Dict with task_title, due_date, time_left, priority
            
        Returns:
            Adaptive Card JSON
        """
        priority_color = {
            "high": "Attention",
            "medium": "Warning",
            "low": "Good"
        }.get(deadline_data.get("priority", "medium"), "Warning")
        
        return {
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "type": "AdaptiveCard",
            "version": "1.4",
            "body": [
                {
                    "type": "TextBlock",
                    "text": "⏰ Nhắc nhở hạn chót",
                    "weight": "Bolder",
                    "size": "Large",
                    "color": priority_color
                },
                {
                    "type": "FactSet",
                    "facts": [
                        {
                            "title": "Nhiệm vụ:",
                            "value": deadline_data.get("task_title", "")
                        },
                        {
                            "title": "Hạn chót:",
                            "value": deadline_data.get("due_date", "")
                        },
                        {
                            "title": "Thời gian còn lại:",
                            "value": deadline_data.get("time_left", "")
                        }
                    ]
                },
                {
                    "type": "TextBlock",
                    "text": "Hãy hoàn thành nhiệm vụ đúng hạn nhé!",
                    "wrap": True,
                    "weight": "Bolder"
                }
            ],
            "actions": [
                {
                    "type": "Action.OpenUrl",
                    "title": "Xem chi tiết",
                    "url": deadline_data.get("task_url", "https://example.com")
                }
            ]
        }


# Global instance
teams_bot_service = TeamsBotService()


async def send_enrollment_confirmation_teams(conversation_id: str, enrollment_data: Dict) -> Dict:
    """
    Send enrollment confirmation via MS Teams
    
    Args:
        conversation_id: Teams conversation ID 
        enrollment_data: Dict with student_name, course_code, course_name, term, section, schedule
        
    Returns:
        Dict with success status
    """
    card = teams_bot_service.create_enrollment_card(enrollment_data)
    return await teams_bot_service.send_adaptive_card(conversation_id, card)


async def send_deadline_reminder_teams(conversation_id: str, deadline_data: Dict) -> Dict:
    """
    Send deadline reminder via MS Teams
    
    Args:
        conversation_id: Teams conversation ID
        deadline_data: Dict with task_title, due_date, time_left, priority, task_url
        
    Returns:
        Dict with success status
    """
    card = teams_bot_service.create_deadline_card(deadline_data)
    return await teams_bot_service.send_adaptive_card(conversation_id, card)
