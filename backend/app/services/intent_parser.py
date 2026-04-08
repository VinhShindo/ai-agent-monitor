import re
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta, date

logger = logging.getLogger(__name__)


class IntentParser:
    """
    Parse lecturer commands to determine intent and extract entities
    """
    
    # Intent patterns
    INTENT_PATTERNS = {
        "create_group": [
            r"tạo\s+nhóm\s+zalo",
            r"tao\s+nhom\s+zalo",
            r"tạo\s+group",
            r"tạo\s+nhóm",
            r"tao\s+nhom",
        ],
        "add_student": [
            r"thêm\s+sinh\s+viên",
            r"them\s+sinh\s+vien",
            r"add\s+student",
        ],
        "send_reminder": [
            r"gửi\s+nhắc",
            r"gui\s+nhac",
            r"nhắc\s+nhở",
            r"nhac\s+nho",
            r"reminder",
        ],
        "schedule_event": [
            r"đặt\s+lịch",
            r"dat\s+lich",
            r"lên\s+lịch",
            r"len\s+lich",
            r"schedule",
            r"sự\s+kiện",
            r"su\s+kien",
        ],
        "create_deadline": [
            r"deadline",
            r"hạn\s+chót",
            r"han\s+chot",
            r"đến\s+hạn",
            r"den\s+han",
        ],
        "query_schedule": [
            r"xem\s+lịch",
            r"xem\s+thời\s+khóa\s+biểu",
            r"lịch\s+học",
            r"lich\s+hoc",
        ],
        "query_events": [
            r"xem\s+sự\s+kiện",
            r"xem\s+event",
            r"danh\s+sách\s+sự\s+kiện",
        ],
    }
    
    # Entity extraction patterns
    COURSE_PATTERN = r"(?:môn|môn\s+học|course)\s+([A-Z0-9]+(?:\s+[A-Z0-9]+)?)"
    CLASS_PATTERN = r"(?:lớp|class)\s+([A-Za-z]\d+[A-Za-z]+\d*)"
    DATE_PATTERN = r"(\d{1,2})[\/\-](\d{1,2})[\/\-](\d{2,4})"
    TIME_PATTERN = r"(\d{1,2}):(\d{2})(?:\s*-\s*(\d{1,2}):(\d{2}))?"
    DATETIME_PATTERN = r"(\d{1,2})[\/\-](\d{1,2})[\/\-](\d{2,4})(?:\s+(\d{1,2}):(\d{2}))?"
    
    # Day of week keywords
    DAY_KEYWORDS = {
        "thứ hai": 0, "thứ hai": 0, "monday": 0, "t2": 0,
        "thứ ba": 1, "thứ ba": 1, "tuesday": 1, "t3": 1,
        "thứ tư": 2, "thứ tư": 2, "wednesday": 2, "t4": 2,
        "thứ năm": 3, "thứ năm": 3, "thursday": 3, "t5": 3,
        "thứ sáu": 4, "thứ sáu": 4, "friday": 4, "t6": 4,
        "thứ bảy": 5, "thứ bảy": 5, "saturday": 5, "t7": 5,
        "chủ nhật": 6, "chủ nhật": 6, "sunday": 6, "cn": 6,
    }
    
    # Relative time patterns
    RELATIVE_DATE_PATTERN = r"(?:ngày|morning|chiều|tối)?\s*(?:mai|sau|tới|tiếp|tuần\s+này|tuần\s+tiếp|theo)"
    
    def __init__(self):
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Pre-compile regex patterns"""
        self._intent_patterns = {
            intent: [re.compile(p, re.IGNORECASE) for p in patterns]
            for intent, patterns in self.INTENT_PATTERNS.items()
        }
    
    def parse_intent(self, message: str) -> Tuple[str, float]:
        """
        Parse message to determine intent
        
        Args:
            message: User message
            
        Returns:
            Tuple of (intent, confidence)
        """
        message_lower = message.lower()
        scores = {}
        
        for intent, patterns in self._intent_patterns.items():
            score = 0
            for pattern in patterns:
                if pattern.search(message_lower):
                    score += 1
            if score > 0:
                scores[intent] = score
        
        if not scores:
            return "unknown", 0.0
        
        max_intent = max(scores, key=scores.get)
        max_score = scores[max_intent]
        confidence = min(1.0, max_score / 2.0)
        
        return max_intent, confidence
    
    def extract_course(self, message: str) -> Optional[str]:
        """Extract course name/code from message"""
        match = re.search(self.COURSE_PATTERN, message, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None
    
    def extract_class(self, message: str) -> Optional[str]:
        """Extract class code from message"""
        match = re.search(self.CLASS_PATTERN, message, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None
    
    def extract_date(self, message: str) -> Optional[date]:
        """Extract date from message"""
        match = re.search(self.DATE_PATTERN, message)
        if match:
            try:
                day, month, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
                if year < 100:
                    year += 2000
                return date(year, month, day)
            except ValueError:
                pass
        return None
    
    def extract_time(self, message: str) -> Optional[Tuple[str, str]]:
        """Extract time from message"""
        match = re.search(self.TIME_PATTERN, message)
        if match:
            start_h = int(match.group(1))
            start_m = int(match.group(2))
            start_time = f"{start_h:02d}:{start_m:02d}"
            
            if match.group(3):
                end_h = int(match.group(3))
                end_m = int(match.group(4)) if match.group(4) else 0
                end_time = f"{end_h:02d}:{end_m:02d}"
                return (start_time, end_time)
            
            return (start_time, None)
        return None
    
    def extract_datetime(self, message: str) -> Optional[datetime]:
        """Extract datetime from message"""
        match = re.search(self.DATETIME_PATTERN, message)
        if match:
            try:
                day, month, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
                if year < 100:
                    year += 2000
                
                if match.group(4):
                    hour = int(match.group(4))
                    minute = int(match.group(5)) if match.group(5) else 0
                    return datetime(year, month, day, hour, minute)
                
                return datetime(year, month, day)
            except ValueError:
                pass
        return None
    
    def extract_relative_date(self, message: str) -> Optional[date]:
        """Extract relative date (today, tomorrow, next week)"""
        message_lower = message.lower()
        
        # Check for "today", "hôm nay", "nay"
        if any(kw in message_lower for kw in ["hôm nay", "hom nay", "nay", "today"]):
            return date.today()
        
        # Check for "tomorrow", "ngày mai"
        if any(kw in message_lower for kw in ["ngày mai", "ngay mai", "tomorrow", "mai"]):
            return date.today() + timedelta(days=1)
        
        # Check for day of week
        for day_name, day_num in self.DAY_KEYWORDS.items():
            if day_name in message_lower:
                # Calculate days until this day
                current_weekday = date.today().weekday()
                days_until = (day_num - current_weekday) % 7
                if days_until == 0:
                    days_until = 7  # Next week if mentioned in past context
                return date.today() + timedelta(days=days_until)
        
        # Check for "next week"
        if "tuần sau" in message_lower or "tuan sau" in message_lower or "next week" in message_lower:
            return date.today() + timedelta(weeks=1)
        
        return None
    
    def extract_entities(self, message: str) -> Dict:
        """
        Extract all entities from message
        
        Args:
            message: User message
            
        Returns:
            Dict with extracted entities
        """
        entities = {
            "course": self.extract_course(message),
            "class_code": self.extract_class(message),
            "date": self.extract_date(message),
            "time": self.extract_time(message),
            "datetime": self.extract_datetime(message),
            "relative_date": self.extract_relative_date(message),
        }
        
        # Clean up None values
        entities = {k: v for k, v in entities.items() if v is not None}
        
        return entities
    
    def parse_create_group(self, message: str) -> Dict:
        """
        Parse create group command
        
        Expected: "Tạo nhóm Zalo cho môn A của lớp B"
        Also handles: "Tạo nhóm Zalo cho lớp lập trình IoT lớp D16CNTT2"
        
        Returns:
            Dict with course_name, class_code, course_code
        """
        # Extract class code first (look for codes like D16CNTT2, K16, etc.)
        class_code = self.extract_class(message)
        
        # If standard class pattern fails, try to find common class code patterns
        if not class_code:
            code_match = re.search(r'\b([A-Za-z]\d+[A-Za-z]+\d*)\b', message)
            if code_match:
                class_code = code_match.group(1).strip()
        
        # Try to extract course name with multiple strategies
        course_name = None
        
        # Strategy 0: Handle "cho [course] cho lớp [code]" pattern (double "cho")
        if class_code:
            # "tạo nhóm zalo cho lớp học máy cho lớp D16CNTT2"
            # "tạo nhóm zalo cho môn học máy cho lớp D16CNTT2"
            double_cho = re.search(
                rf"cho\s+(?:môn\s+|lớp\s+)?(.+?)\s+cho\s+(?:lớp|class)\s+{re.escape(class_code)}",
                message, re.IGNORECASE
            )
            if double_cho:
                course_name = double_cho.group(1).strip()
        
        # Strategy 1: "môn X" or "cua mon X"
        if not course_name:
            course_match = re.search(r"(?:môn|cua\s+mon)\s+([A-Za-zÀ-ỹ\s]+?)(?:\s+của|\s+cho|\s+lớp|\s+lop|\s+class|$)", message, re.IGNORECASE)
            if course_match:
                course_name = course_match.group(1).strip()
        
        # Strategy 2: Extract between "cho" and the class code pattern
        if not course_name and class_code:
            # "tạo nhóm zalo cho lớp lập trình IoT lớp D16CNTT2"
            # → extract "lập trình IoT" between "cho" and last "lớp <CLASS_CODE>"
            pattern = rf"cho\s+(?:lớp\s+)?(.+?)\s+(?:lớp|class)\s+{re.escape(class_code)}"
            mid_match = re.search(pattern, message, re.IGNORECASE)
            if mid_match:
                course_name = mid_match.group(1).strip()
        
        # Strategy 3: Extract between "cho" and end of message (no class code found yet)
        if not course_name:
            cho_match = re.search(r"cho\s+(?:môn\s+|lớp\s+)?(.+?)$", message, re.IGNORECASE)
            if cho_match:
                extracted = cho_match.group(1).strip()
                # Remove class code from end if present
                if class_code:
                    extracted = re.sub(rf"\s*(?:lớp|class)?\s*{re.escape(class_code)}\s*$", "", extracted, flags=re.IGNORECASE).strip()
                if extracted:
                    course_name = extracted
        
        # Strategy 4: No "cho" keyword - look after "zalo" keyword
        if not course_name and class_code:
            zalo_match = re.search(
                rf"(?:zalo|nhóm)\s+(?:lớp\s+)?(.+?)\s+(?:lớp|class)\s+{re.escape(class_code)}",
                message, re.IGNORECASE
            )
            if zalo_match:
                course_name = zalo_match.group(1).strip()
        
        # Clean up: remove trailing/leading junk words from course name
        if course_name:
            course_name = re.sub(r'\s+(cho|của|lớp|class)\s*$', '', course_name, flags=re.IGNORECASE).strip()
            course_name = re.sub(r'^(zalo|nhóm|group)\s+(?:lớp\s+)?', '', course_name, flags=re.IGNORECASE).strip()
        
        # If no course name, try to get course code
        course_code = self.extract_course(message)
        
        # If still no course name, use course code as fallback
        if not course_name and course_code:
            course_name = course_code
        
        logger.info(f"parse_create_group: course_name={course_name}, class_code={class_code}, course_code={course_code}")
        
        return {
            "course_name": course_name,
            "class_code": class_code,
            "course_code": course_code,
        }
    
    def parse_schedule_event(self, message: str) -> Dict:
        """
        Parse schedule event command
        
        Returns:
            Dict with event details
        """
        event_data = {
            "title": None,
            "description": None,
            "date": None,
            "time": None,
        }
        
        # Extract date or datetime
        if event_data.get("datetime"):
            event_data["date"] = event_data["datetime"].date()
            event_data["time"] = event_data["datetime"].strftime("%H:%M")
        
        # Try relative date
        relative_date = self.extract_relative_date(message)
        if relative_date:
            event_data["date"] = relative_date
        
        # Extract title from message (everything after event keywords)
        event_keywords = ["sự kiện", "su kien", "event", "lịch", "lich", "đặt lịch", "dat lich"]
        for kw in event_keywords:
            if kw in message.lower():
                parts = message.lower().split(kw)
                if len(parts) > 1:
                    title = parts[1].strip().strip(".,:")
                    if title:
                        event_data["title"] = title[:255]
                        break
        
        return event_data
    
    def parse_deadline(self, message: str) -> Dict:
        """
        Parse deadline command
        
        Returns:
            Dict with deadline details
        """
        deadline_data = {
            "title": None,
            "description": None,
            "due_date": None,
            "due_time": None,
        }
        
        # Extract date
        deadline_data["due_date"] = self.extract_date(message)
        
        # Extract time
        time_data = self.extract_time(message)
        if time_data:
            deadline_data["due_time"] = time_data[0]
        
        # Try datetime
        dt = self.extract_datetime(message)
        if dt:
            deadline_data["due_date"] = dt.date()
            deadline_data["due_time"] = dt.strftime("%H:%M")
        
        # Try relative date
        relative_date = self.extract_relative_date(message)
        if relative_date and not deadline_data["due_date"]:
            deadline_data["due_date"] = relative_date
        
        # Extract title
        deadline_keywords = ["deadline", "hạn chót", "han chot", "nộp", "nop", "submit"]
        for kw in deadline_keywords:
            if kw in message.lower():
                idx = message.lower().find(kw)
                title_part = message[idx + len(kw):].strip().strip(".,:")
                if title_part:
                    # Find next date/time to limit title
                    date_match = re.search(self.DATE_PATTERN, title_part)
                    if date_match:
                        title_part = title_part[:date_match.start()].strip()
                    deadline_data["title"] = title_part[:255]
                    break
        
        return deadline_data
    
    def full_parse(self, message: str) -> Dict:
        """
        Full parse of a message
        
        Args:
            message: User message
            
        Returns:
            Dict with intent and all extracted data
        """
        intent, confidence = self.parse_intent(message)
        
        result = {
            "intent": intent,
            "confidence": confidence,
            "entities": self.extract_entities(message),
        }
        
        # Additional parsing based on intent
        if intent == "create_group":
            result["create_group_data"] = self.parse_create_group(message)
        elif intent == "schedule_event":
            result["event_data"] = self.parse_schedule_event(message)
        elif intent == "create_deadline":
            result["deadline_data"] = self.parse_deadline(message)
        
        return result


intent_parser = IntentParser()