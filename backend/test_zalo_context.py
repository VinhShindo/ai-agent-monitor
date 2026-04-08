"""
Test script to verify Zalo tools receive context with lecturer_id
"""
import sys
import asyncio
from pathlib import Path

# Fix encoding for Windows console
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

sys.path.insert(0, str(Path(__file__).parent))

from app.database import SessionLocal
from app.models.lecturer import Lecturer
from app.services.multi_agent_system import lecturer_multi_agent_system

async def test_zalo_context():
    db = SessionLocal()
    try:
        # Get first lecturer
        lecturer = db.query(Lecturer).first()
        if not lecturer:
            print("❌ Không tìm thấy giảng viên")
            return
        
        print(f"✅ Testing with lecturer: ID={lecturer.id}, Code={lecturer.lecturer_code}")
        
        # Build context like the real endpoint does
        context = {
            "lecturer_info": {
                "full_name": "Test Lecturer",
                "department": lecturer.department or "IT",
                "title": lecturer.title or "Giảng viên",
            },
            "user_info": {
                "user_id": 1,
                "lecturer_id": lecturer.id,  # This is the key field!
                "full_name": "Test Lecturer",
            },
            "conversation_history": [],
            "conversation_summary": "",
            "long_term_memories": [],
        }
        
        print(f"\n📋 Context user_info: {context['user_info']}")
        print(f"🔑 lecturer_id in context: {context['user_info']['lecturer_id']}")
        
        # Test query
        message = "Cho tôi danh sách nhóm Zalo"
        print(f"\n💬 Query: {message}")
        print("\n🔄 Processing with streaming...\n")
        
        # Process with streaming
        events = []
        async for event in lecturer_multi_agent_system.process_stream(
            message=message,
            context=context,
            preferred_agent=None,
            model_preference='fast',
            db=db
        ):
            event_type = event.get('type')
            print(f"📡 Event: {event_type}")
            
            if event_type == 'routing':
                print(f"   → Agent: {event.get('agent')}")
            elif event_type == 'action':
                print(f"   → Tool: {event.get('tool')}")
                print(f"   → Input: {event.get('input')}")
            elif event_type == 'observation':
                obs = event.get('content', '')[:200]
                print(f"   → Result: {obs}...")
            elif event_type == 'answer':
                answer = event.get('content', '')
                print(f"\n✅ Final Answer:\n{answer}\n")
            
            events.append(event)
        
        # Check if tool was called
        tool_calls = [e for e in events if e.get('type') == 'action']
        if tool_calls:
            print(f"✅ Tool was called: {tool_calls[0].get('tool')}")
            print(f"✅ Tool input: {tool_calls[0].get('input')}")
        else:
            print("❌ No tool was called!")
        
        # Check if we got results
        observations = [e for e in events if e.get('type') == 'observation']
        if observations:
            print(f"✅ Got {len(observations)} observations")
        else:
            print("❌ No observations received!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(test_zalo_context())
