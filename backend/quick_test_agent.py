#!/usr/bin/env python
"""Quick test for ReAct Agent with fixed database tools"""
import asyncio
import sys
import logging
from pathlib import Path

# Set logging to see debug info
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(name)s - %(message)s'
)

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.database import SessionLocal
from app.agents.orchestrator import multi_agent_system

async def test_analytics_agent():
    """Test AnalyticsAgent with real database query"""
    print("=" * 70)
    print("🧪 TEST: AnalyticsAgent with ReAct + Database Tools")
    print("=" * 70)
    
    message = "Xem điểm của tôi kỳ này"
    context = {
        "student_info": {
            "student_id": 1,
            "student_code": "SV001",
            "full_name": "Test Student",
            "gpa_4": 3.0,
            "credits_earned": 60,
            "current_semester": 5
        }
    }
    
    db = SessionLocal()
    try:
        print(f"\n📝 Query: {message}")
        print(f"👤 Student ID: {context['student_info']['student_id']}")
        print("\n⏳ Processing...\n")
        
        result = await multi_agent_system.process(
            message=message,
            context=context,
            model_preference="fast",
            db=db
        )
        
        print("=" * 70)
        print("✅ RESULT")
        print("=" * 70)
        print(f"Agent used: {result['agent_used']}")
        print(f"Used ReAct tools: {result.get('used_react_tools', False)}")
        print(f"\n📄 Response:\n{result['response']}\n")
        
        # Verify
        if result['agent_used'] == 'analytics':
            print("✅ Routed to Analytics Agent correctly")
        
        if 'dữ liệu thực' in result['response'].lower() or 'database' in result['response'].lower():
            print("✅ Agent used tools to query database!")
        else:
            print("⚠️  Warning: May not have used tools")
            
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    print("\n🚀 Starting ReAct Agent Test...\n")
    asyncio.run(test_analytics_agent())
    print("\n✅ Test completed!\n")
