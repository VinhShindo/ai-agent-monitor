#!/usr/bin/env python3
"""
Verify Phase 5 Implementation
Quick test to ensure all new tools are properly registered
"""

import sys
sys.path.insert(0, '/hdd3/speech_project/vietlv/datn/FullDATN/backend')

# Import only what we need
from app.services.agent_tools import tool_registry

def verify_phase5():
    print("=" * 80)
    print("🔍 PHASE 5 IMPLEMENTATION VERIFICATION")
    print("=" * 80)
    
    # 1. Check tool registry
    print("\n📋 Tool Registry Status:")
    print(f"   Total tools registered: {len(tool_registry.tools)}")
    
    all_tools = tool_registry.list_all()
    tool_names = [t.name for t in all_tools]
    
    # 2. Check Phase 5 specific tools
    print("\n✅ Phase 5 Tools:")
    phase5_tools = {
        "execute_enrollment": "🎯 Enrollment Execution",
        "generate_quiz": "🧠 Quiz Generator",
        "create_flashcards": "📇 Flashcard Creator",
        "send_zalo_notification": "💬 Zalo OA Notification",
        "send_enrollment_confirmation_zalo": "🎉 Zalo Enrollment Confirmation",
        "send_teams_notification": "🔔 MS Teams Notification",
        "send_enrollment_confirmation_teams": "🎉 Teams Enrollment Confirmation"
    }
    
    missing = []
    for tool_name, description in phase5_tools.items():
        if tool_name in tool_names:
            print(f"   ✅ {tool_name:45} - {description}")
        else:
            print(f"   ❌ {tool_name:45} - MISSING")
            missing.append(tool_name)
    
    # 3. List all tools by category
    print("\n📦 All Tools by Category:")
    from collections import defaultdict
    tools_by_category = defaultdict(list)
    for tool in all_tools:
        tools_by_category[tool.category.value].append(tool.name)
    
    for category, tools in sorted(tools_by_category.items()):
        print(f"\n   {category.upper()} ({len(tools)} tools):")
        for tool_name in sorted(tools):
            print(f"      • {tool_name}")
    
    # 4. Summary
    print("\n" + "=" * 80)
    print("📊 SUMMARY")
    print("=" * 80)
    
    if not missing:
        print("✅ All Phase 5 tools properly registered!")
        print(f"✅ Total tools: {len(tool_registry.tools)}")
        print(f"✅ Phase 5 tools: {len(phase5_tools)}")
        print("\n🎉 PHASE 5 IMPLEMENTATION: VERIFIED ✅")
        return True
    else:
        print(f"❌ Missing from tool registry: {', '.join(missing)}")
        print("\n⚠️ PHASE 5 IMPLEMENTATION: INCOMPLETE")
        return False
    
if __name__ == "__main__":
    try:
        success = verify_phase5()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Error during verification: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
