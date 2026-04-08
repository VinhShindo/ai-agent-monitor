"""
Zalo Official Account (OA) Integration Service
Provides messaging capabilities via Zalo OA API for Vietnamese users
"""

import os
import json
import aiohttp
import logging
from typing import Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class ZaloOAService:
    """
    Zalo OA Service for sending messages and notifications
    
    Zalo OA API Documentation: https://developers.zalo.me/docs/api/official-account-api
    """
    
    def __init__(self):
        self.app_id = os.getenv("ZALO_APP_ID", "")
        self.app_secret = os.getenv("ZALO_APP_SECRET", "")
        self.oa_id = os.getenv("ZALO_OA_ID", "")
        self.access_token = os.getenv("ZALO_ACCESS_TOKEN", "")
        
        self.base_url = "https://openapi.zalo.me/v2.0/oa"
        
        # Check if configured
        self.is_configured = bool(self.app_id and self.app_secret and self.oa_id)
        
        if not self.is_configured:
            logger.debug("Zalo OA is not configured. Set ZALO_APP_ID, ZALO_APP_SECRET, ZALO_OA_ID, ZALO_ACCESS_TOKEN environment variables.")
    
    async def _make_request(self, endpoint: str, method: str = "POST", data: Dict = None) -> Dict:
        """Make authenticated request to Zalo OA API"""
        if not self.is_configured:
            return {
                "success": False,
                "error": "Zalo OA is not configured"
            }
        
        url = f"{self.base_url}/{endpoint}"
        headers = {
            "access_token": self.access_token,
            "Content-Type": "application/json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                if method == "POST":
                    async with session.post(url, headers=headers, json=data) as response:
                        result = await response.json()
                        return result
                else:
                    async with session.get(url, headers=headers, params=data) as response:
                        result = await response.json()
                        return result
        except Exception as e:
            logger.error(f"Zalo OA API request failed: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def send_text_message(self, user_id: str, message: str) -> Dict:
        """
        Send a text message to a user via Zalo OA
        
        Args:
            user_id: Zalo user ID (received from webhook or user interaction)
            message: Text message content
            
        Returns:
            Dict with success status and message_id or error
        """
        if not self.is_configured:
            logger.warning(f"Zalo OA not configured. Would send to {user_id}: {message}")
            return {
                "success": False,
                "error": "Zalo OA not configured",
                "simulated": True
            }
        
        data = {
            "recipient": {
                "user_id": user_id
            },
            "message": {
                "text": message
            }
        }
        
        result = await self._make_request("message", "POST", data)
        
        if result.get("error") == 0:
            logger.info(f"✅ Sent Zalo message to {user_id}")
            return {
                "success": True,
                "message_id": result.get("data", {}).get("message_id"),
                "timestamp": datetime.now().isoformat()
            }
        else:
            logger.error(f"❌ Failed to send Zalo message: {result.get('message')}")
            return {
                "success": False,
                "error": result.get("message", "Unknown error")
            }
    
    async def send_template_message(self, user_id: str, template_id: str, template_data: Dict) -> Dict:
        """
        Send a template message (e.g., enrollment confirmation, deadline reminder)
        
        Args:
            user_id: Zalo user ID
            template_id: Template ID registered in Zalo OA dashboard
            template_data: Template parameters
            
        Returns:
            Dict with success status
        """
        if not self.is_configured:
            logger.warning(f"Zalo OA not configured. Would send template {template_id} to {user_id}")
            return {
                "success": False,
                "error": "Zalo OA not configured",
                "simulated": True
            }
        
        data = {
            "recipient": {
                "user_id": user_id
            },
            "message": {
                "attachment": {
                    "type": "template",
                    "payload": {
                        "template_type": template_id,
                        "elements": [template_data]
                    }
                }
            }
        }
        
        result = await self._make_request("message", "POST", data)
        
        if result.get("error") == 0:
            logger.info(f"✅ Sent Zalo template {template_id} to {user_id}")
            return {
                "success": True,
                "message_id": result.get("data", {}).get("message_id"),
                "timestamp": datetime.now().isoformat()
            }
        else:
            logger.error(f"❌ Failed to send Zalo template: {result.get('message')}")
            return {
                "success": False,
                "error": result.get("message", "Unknown error")
            }
    
    async def send_list_message(self, user_id: str, title: str, items: list) -> Dict:
        """
        Send a list message (e.g., course options, schedule)
        
        Args:
            user_id: Zalo user ID
            title: List title
            items: List of items [{"title": "...", "subtitle": "...", "image_url": "..."}]
            
        Returns:
            Dict with success status
        """
        if not self.is_configured:
            logger.warning(f"Zalo OA not configured. Would send list to {user_id}: {title}")
            return {
                "success": False,
                "error": "Zalo OA not configured",
                "simulated": True
            }
        
        data = {
            "recipient": {
                "user_id": user_id
            },
            "message": {
                "attachment": {
                    "type": "template",
                    "payload": {
                        "template_type": "list",
                        "elements": items
                    }
                }
            }
        }
        
        result = await self._make_request("message", "POST", data)
        
        if result.get("error") == 0:
            logger.info(f"✅ Sent Zalo list to {user_id}: {title}")
            return {
                "success": True,
                "message_id": result.get("data", {}).get("message_id"),
                "timestamp": datetime.now().isoformat()
            }
        else:
            logger.error(f"❌ Failed to send Zalo list: {result.get('message')}")
            return {
                "success": False,
                "error": result.get("message", "Unknown error")
            }


# Global instance
zalo_oa_service = ZaloOAService()


async def send_enrollment_confirmation_zalo(user_id: str, enrollment_data: Dict) -> Dict:
    """
    Send enrollment confirmation via Zalo OA
    
    Args:
        user_id: Zalo user ID
        enrollment_data: Dict with keys: student_name, course_code, course_name, term, section
        
    Returns:
        Dict with success status
    """
    message = f"""🎉 Xác nhận đăng ký thành công!

Sinh viên: {enrollment_data.get('student_name')}
Môn học: {enrollment_data.get('course_code')} - {enrollment_data.get('course_name')}
Học kỳ: {enrollment_data.get('term')}
Lớp: {enrollment_data.get('section')}

Vui lòng kiểm tra thông tin trên hệ thống."""
    
    return await zalo_oa_service.send_text_message(user_id, message)


async def send_deadline_reminder_zalo(user_id: str, deadline_data: Dict) -> Dict:
    """
    Send deadline reminder via Zalo OA
    
    Args:
        user_id: Zalo user ID
        deadline_data: Dict with keys: task_title, due_date, time_left
        
    Returns:
        Dict with success status
    """
    message = f"""⏰ Nhắc nhở hạn chót!

Nhiệm vụ: {deadline_data.get('task_title')}
Hạn chót: {deadline_data.get('due_date')}
Thời gian còn lại: {deadline_data.get('time_left')}

Hãy hoàn thành nhiệm vụ đúng hạn nhé!"""
    
    return await zalo_oa_service.send_text_message(user_id, message)
