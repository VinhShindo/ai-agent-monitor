"""
Test streaming ReAct endpoint
"""
import asyncio
import json
from app.services.multi_agent_system import multi_agent_system

async def test_streaming():
    print("🚀 Testing ReAct Streaming Process...\n")
    
    # Mock context
    context = {
        "student_info": {
            "student_id": 1,
            "student_code": "SV001",
            "full_name": "Test Student",
            "current_semester": 5,
            "gpa_4": 3.2,
            "gpa_10": 8.0,
        },
        "conversation_history": [],
        "conversation_summary": None,
        "long_term_memories": []
    }
    
    message = "Xem điểm của tôi kỳ này"
    
    print(f"📝 Query: {message}\n")
    print("=" * 70)
    
    try:
        # Import database
        from app.database import SessionLocal
        db = SessionLocal()
        
        # Stream events
        event_count = 0
        async for event in multi_agent_system.process_stream(
            message=message,
            context=context,
            db=db
        ):
            event_count += 1
            event_type = event.get('type')
            
            if event_type == 'routing':
                print(f"\n🎯 ROUTING")
                print(f"   Agent: {event.get('agent')}")
                print(f"   Mode: {event.get('mode')}")
                
            elif event_type == 'iteration_start':
                print(f"\n🔄 ITERATION {event.get('iteration')}/{event.get('max_iterations')}")
                
            elif event_type == 'thought':
                print(f"\n💭 THOUGHT:")
                print(f"   {event.get('content')}")
                
            elif event_type == 'action':
                print(f"\n⚡ ACTION:")
                print(f"   Tool: {event.get('tool')}")
                print(f"   Input: {json.dumps(event.get('input'), ensure_ascii=False)}")
                
            elif event_type == 'observation':
                print(f"\n👁️  OBSERVATION:")
                content = event.get('content', '')
                is_error = event.get('is_error', False)
                if is_error:
                    print(f"   ❌ {content}")
                else:
                    # Show first 200 chars
                    display = content[:200] + "..." if len(content) > 200 else content
                    print(f"   ✅ {display}")
                    full_length = len(event.get('content_full', ''))
                    print(f"   (Full data: {full_length} chars)")
                    
            elif event_type == 'answer':
                print(f"\n✅ FINAL ANSWER:")
                print(f"   {event.get('content')}")
                print(f"   Total steps: {event.get('total_steps')}")
                
            elif event_type == 'error':
                print(f"\n❌ ERROR:")
                print(f"   {event.get('message')}")
        
        print("\n" + "=" * 70)
        print(f"✅ Stream completed! Total events: {event_count}")
        
        db.close()
        
    except Exception as e:
        print(f"\n❌ Error during streaming: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_streaming())
