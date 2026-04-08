"""
Google API Monitor - Quota tracking and rate limiting for Google Workspace APIs
Prevents quota exhaustion and API failures
"""
import logging
import time
from typing import Dict, Optional, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading

logger = logging.getLogger(__name__)


class GoogleAPIService(Enum):
    """Google API services we use"""
    SHEETS = "sheets"
    DOCS = "docs"
    CALENDAR = "calendar"
    GMAIL = "gmail"
    DRIVE = "drive"


@dataclass
class QuotaLimit:
    """Quota limits for a specific API"""
    requests_per_minute: int = 60
    requests_per_day: int = 10000
    requests_per_100_seconds: int = 100  # For burst protection


@dataclass
class APIUsageStats:
    """Usage statistics for an API"""
    total_requests: int = 0
    total_errors: int = 0
    last_request_time: Optional[datetime] = None
    requests_last_minute: List[datetime] = field(default_factory=list)
    requests_last_100s: List[datetime] = field(default_factory=list)
    requests_today: int = 0
    day_start: datetime = field(default_factory=lambda: datetime.now().replace(hour=0, minute=0, second=0, microsecond=0))


class GoogleAPIMonitor:
    """
    Monitor and control Google API usage
    - Track quota consumption
    - Rate limiting with backoff
    - Alert before hitting limits
    """
    
    # Default quota limits (can be overridden)
    DEFAULT_LIMITS = {
        GoogleAPIService.SHEETS: QuotaLimit(
            requests_per_minute=60,
            requests_per_day=500,  # Free tier limit
            requests_per_100_seconds=100
        ),
        GoogleAPIService.DOCS: QuotaLimit(
            requests_per_minute=60,
            requests_per_day=500,
            requests_per_100_seconds=100
        ),
        GoogleAPIService.CALENDAR: QuotaLimit(
            requests_per_minute=60,
            requests_per_day=1000000,  # Very high, rarely hit
            requests_per_100_seconds=100
        ),
        GoogleAPIService.GMAIL: QuotaLimit(
            requests_per_minute=250,
            requests_per_day=1000000,
            requests_per_100_seconds=250
        ),
        GoogleAPIService.DRIVE: QuotaLimit(
            requests_per_minute=1200,
            requests_per_day=1000000,
            requests_per_100_seconds=1200
        ),
    }
    
    def __init__(self):
        self.limits = self.DEFAULT_LIMITS.copy()
        self.stats: Dict[GoogleAPIService, APIUsageStats] = {
            service: APIUsageStats() for service in GoogleAPIService
        }
        self._lock = threading.Lock()
        self.warning_threshold = 0.8  # Warn at 80% quota
        self.critical_threshold = 0.95  # Critical at 95% quota
    
    def _clean_old_requests(self, service: GoogleAPIService):
        """Remove old requests from tracking lists"""
        now = datetime.now()
        stats = self.stats[service]
        
        # Clean minute list (keep last 60 seconds)
        minute_ago = now - timedelta(seconds=60)
        stats.requests_last_minute = [t for t in stats.requests_last_minute if t > minute_ago]
        
        # Clean 100s list (keep last 100 seconds)
        hundred_seconds_ago = now - timedelta(seconds=100)
        stats.requests_last_100s = [t for t in stats.requests_last_100s if t > hundred_seconds_ago]
        
        # Reset daily counter if new day
        if now.date() > stats.day_start.date():
            stats.requests_today = 0
            stats.day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    
    def check_rate_limit(self, service: GoogleAPIService) -> Tuple[bool, Optional[str]]:
        """
        Check if request can be made without exceeding rate limits
        
        Returns:
            (can_proceed, reason_if_blocked)
        """
        with self._lock:
            self._clean_old_requests(service)
            
            stats = self.stats[service]
            limits = self.limits[service]
            
            # Check per-minute limit
            if len(stats.requests_last_minute) >= limits.requests_per_minute:
                return False, f"Rate limit: {limits.requests_per_minute} requests/minute exceeded"
            
            # Check per-100-seconds limit
            if len(stats.requests_last_100s) >= limits.requests_per_100_seconds:
                return False, f"Rate limit: {limits.requests_per_100_seconds} requests/100s exceeded"
            
            # Check daily limit
            if stats.requests_today >= limits.requests_per_day:
                return False, f"Daily quota exhausted: {limits.requests_per_day} requests/day"
            
            # All checks passed
            return True, None
    
    def record_request(self, service: GoogleAPIService, success: bool = True):
        """Record a completed API request"""
        with self._lock:
            now = datetime.now()
            stats = self.stats[service]
            limits = self.limits[service]
            
            # Update counters
            stats.total_requests += 1
            stats.requests_today += 1
            stats.last_request_time = now
            stats.requests_last_minute.append(now)
            stats.requests_last_100s.append(now)
            
            if not success:
                stats.total_errors += 1
            
            # Check if approaching limits
            minute_usage = len(stats.requests_last_minute) / limits.requests_per_minute
            daily_usage = stats.requests_today / limits.requests_per_day
            
            # Warning at 80%
            if minute_usage >= self.warning_threshold:
                logger.warning(f"{service.value} API: {minute_usage:.0%} of minute quota used")
            
            if daily_usage >= self.warning_threshold:
                logger.warning(f"{service.value} API: {daily_usage:.0%} of daily quota used ({stats.requests_today}/{limits.requests_per_day})")
            
            # Critical at 95%
            if minute_usage >= self.critical_threshold:
                logger.critical(f"{service.value} API: CRITICAL - {minute_usage:.0%} of minute quota used")
            
            if daily_usage >= self.critical_threshold:
                logger.critical(f"{service.value} API: CRITICAL - {daily_usage:.0%} of daily quota used")
    
    def record_error(self, service: GoogleAPIService, error: Exception):
        """Record an API error"""
        with self._lock:
            stats = self.stats[service]
            stats.total_errors += 1
            
            error_msg = str(error).lower()
            
            # Detect quota errors
            if any(keyword in error_msg for keyword in ['quota', 'rate limit', '429', 'too many requests']):
                logger.error(f"{service.value} API quota/rate limit error: {error}")
                # Mark all today's quota as used to prevent further requests
                stats.requests_today = self.limits[service].requests_per_day
            else:
                logger.error(f"{service.value} API error: {error}")
    
    def get_usage_report(self, service: GoogleAPIService) -> Dict:
        """Get detailed usage report for a service"""
        with self._lock:
            self._clean_old_requests(service)
            
            stats = self.stats[service]
            limits = self.limits[service]
            
            return {
                "service": service.value,
                "total_requests": stats.total_requests,
                "total_errors": stats.total_errors,
                "error_rate": stats.total_errors / max(stats.total_requests, 1),
                "last_request": stats.last_request_time.isoformat() if stats.last_request_time else None,
                "usage": {
                    "per_minute": {
                        "current": len(stats.requests_last_minute),
                        "limit": limits.requests_per_minute,
                        "percentage": len(stats.requests_last_minute) / limits.requests_per_minute,
                    },
                    "per_day": {
                        "current": stats.requests_today,
                        "limit": limits.requests_per_day,
                        "percentage": stats.requests_today / limits.requests_per_day,
                    },
                },
            }
    
    def get_all_usage_reports(self) -> List[Dict]:
        """Get usage reports for all services"""
        return [self.get_usage_report(service) for service in GoogleAPIService]
    
    def wait_if_needed(self, service: GoogleAPIService, max_wait: float = 5.0) -> bool:
        """
        Wait if rate limit exceeded (with max wait time)
        
        Returns:
            True if can proceed, False if max wait exceeded
        """
        can_proceed, reason = self.check_rate_limit(service)
        
        if can_proceed:
            return True
        
        logger.warning(f"Rate limit hit for {service.value}: {reason}. Waiting...")
        
        # Calculate wait time
        stats = self.stats[service]
        
        if stats.requests_last_minute:
            # Wait until oldest request in minute window expires
            oldest = min(stats.requests_last_minute)
            wait_time = 60 - (datetime.now() - oldest).total_seconds()
            wait_time = max(0, min(wait_time, max_wait))
        else:
            wait_time = 1.0  # Default 1 second
        
        if wait_time > max_wait:
            logger.error(f"Required wait time ({wait_time:.1f}s) exceeds max ({max_wait}s)")
            return False
        
        time.sleep(wait_time)
        return True
    
    def update_limits(self, service: GoogleAPIService, limits: QuotaLimit):
        """Update quota limits for a service (e.g., after API upgrade)"""
        with self._lock:
            self.limits[service] = limits
            logger.info(f"Updated quota limits for {service.value}: {limits}")
    
    def reset_daily_counter(self, service: GoogleAPIService):
        """Manually reset daily counter (for testing or after quota refresh)"""
        with self._lock:
            stats = self.stats[service]
            stats.requests_today = 0
            stats.day_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            logger.info(f"Reset daily counter for {service.value}")


# Global monitor instance
google_api_monitor = GoogleAPIMonitor()


# Decorator for automatic monitoring
def monitor_google_api(service: GoogleAPIService):
    """
    Decorator to automatically monitor Google API calls
    
    Usage:
        @monitor_google_api(GoogleAPIService.SHEETS)
        async def my_sheets_function():
            ...
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Check rate limit
            if not google_api_monitor.wait_if_needed(service, max_wait=3.0):
                raise Exception(f"{service.value} API rate limit exceeded, please retry later")
            
            # Execute function
            try:
                result = await func(*args, **kwargs)
                google_api_monitor.record_request(service, success=True)
                return result
            except Exception as e:
                google_api_monitor.record_error(service, e)
                raise
        
        return wrapper
    return decorator
