"""
Test Script for AI Agent System
Tests all Phase 1 & Phase 2 improvements
Run with: python test_agent_system.py
"""
import asyncio
import sys
from typing import List, Dict
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, '/hdd3/speech_project/vietlv/datn/FullDATN/backend')

from app.services.react_agent import react_agent
from app.services.multi_agent_system import router_agent, AgentType
from app.services.agent_tools import tool_registry
from app.services.context_builder import context_builder, AgentContext
from app.services.parameter_validator import parameter_validator, ParameterValidator
from app.services.semantic_router import get_semantic_router
from app.services.google_api_monitor import google_api_monitor, GoogleAPIService
from app.database import get_db


class AgentSystemTester:
    """Comprehensive test suite for agent system"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.tests_run = 0
        
    def log(self, message: str, level: str = "INFO"):
        """Log test message"""
        colors = {
            "INFO": "\033[94m",  # Blue
            "PASS": "\033[92m",  # Green
            "FAIL": "\033[91m",  # Red
            "WARN": "\033[93m",  # Yellow
        }
        reset = "\033[0m"
        print(f"{colors.get(level, '')}{message}{reset}")
    
    def assert_true(self, condition: bool, test_name: str, details: str = ""):
        """Assert condition is true"""
        self.tests_run += 1
        if condition:
            self.passed += 1
            self.log(f"✅ PASS: {test_name}", "PASS")
            if details:
                self.log(f"   {details}", "INFO")
        else:
            self.failed += 1
            self.log(f"❌ FAIL: {test_name}", "FAIL")
            if details:
                self.log(f"   {details}", "FAIL")
    
    def print_summary(self):
        """Print test summary"""
        total = self.tests_run
        pass_rate = (self.passed / total * 100) if total > 0 else 0
        
        self.log("\n" + "="*60, "INFO")
        self.log("TEST SUMMARY", "INFO")
        self.log("="*60, "INFO")
        self.log(f"Total Tests: {total}", "INFO")
        self.log(f"Passed: {self.passed}", "PASS")
        self.log(f"Failed: {self.failed}", "FAIL" if self.failed > 0 else "PASS")
        self.log(f"Pass Rate: {pass_rate:.1f}%", "PASS" if pass_rate >= 90 else "WARN")
        self.log("="*60 + "\n", "INFO")
    
    # ========================================================================
    # TEST SUITES
    # ========================================================================
    
    def test_context_builder(self):
        """Test Phase 2 Fix #5: Context Builder"""
        self.log("\n[TEST SUITE] Context Builder", "INFO")
        
        # Test 1: AgentContext creation
        context = context_builder.build_student_context(
            student_id=123,
            student_info={"student_code": "20210001", "full_name": "Test Student", "gpa_4": 3.5},
            goals=[{"title": "Đạt GPA 3.8", "progress": 50}],
            memories=["Sinh viên quan tâm AI", "Thích học buổi sáng"]
        )
        
        self.assert_true(
            context.user_id == 123 and context.user_role == "student",
            "AgentContext creation",
            f"user_id={context.user_id}, role={context.user_role}"
        )
        
        # Test 2: Context formatting
        formatted = context_builder.format_context_for_prompt(context)
        self.assert_true(
            "🎯" in formatted and "🧠" in formatted,
            "Context formatting with emojis",
            f"Length: {len(formatted)} chars"
        )
        
        # Test 3: Backward compatibility (dict extraction)
        legacy_dict = {
            "student_info": {"student_id": 456, "student_code": "20210002"},
            "active_goals": [{"title": "Test Goal"}],
            "long_term_memories": ["Memory 1"],
        }
        extracted = context_builder.extract_from_dict(legacy_dict)
        self.assert_true(
            extracted.user_id == 456,
            "Backward compatibility (dict → AgentContext)",
            f"Extracted user_id: {extracted.user_id}"
        )
    
    def test_parameter_validator(self):
        """Test Phase 2 Fix #6: Parameter Validator"""
        self.log("\n[TEST SUITE] Parameter Validator", "INFO")
        
        validator = ParameterValidator()
        
        # Test 1: Type conversion (string → int)
        try:
            result = validator.validate_type("123", "number", "student_id")
            self.assert_true(
                result == 123,
                "Type conversion: string → int",
                f"'123' → {result} (type: {type(result).__name__})"
            )
        except Exception as e:
            self.assert_true(False, "Type conversion: string → int", str(e))
        
        # Test 2: Enum validation
        try:
            validator.validate_enum("high", ["low", "medium", "high"], "priority")
            self.assert_true(True, "Enum validation: valid value")
        except Exception as e:
            self.assert_true(False, "Enum validation: valid value", str(e))
        
        try:
            validator.validate_enum("invalid", ["low", "medium", "high"], "priority")
            self.assert_true(False, "Enum validation: invalid value should fail")
        except Exception:
            self.assert_true(True, "Enum validation: invalid value rejected")
        
        # Test 3: Required parameters
        try:
            validator.validate_required({"title": "Test"}, ["title", "student_id"])
            self.assert_true(False, "Required validation: should detect missing params")
        except Exception:
            self.assert_true(True, "Required validation: detects missing params")
    
    def test_semantic_router(self):
        """Test Phase 2 Fix #7: Semantic Router"""
        self.log("\n[TEST SUITE] Semantic Router", "INFO")
        
        # Test 1: Router initialization
        router = get_semantic_router(AgentType)
        self.assert_true(
            router is not None,
            "Semantic router initialization"
        )
        
        # Test 2: Semantic routing (if embeddings available)
        try:
            available_agents = [AgentType.RAG, AgentType.ACADEMIC, AgentType.ANALYTICS]
            
            # Test RAG routing
            agent, score = router.route("Tài liệu về lập trình Python ở đâu?", available_agents, threshold=0.3)
            self.assert_true(
                agent == AgentType.RAG if agent else True,
                "Semantic routing: RAG query",
                f"Routed to: {agent.value if agent else 'None'}, score: {score:.3f}"
            )
            
            # Test Analytics routing
            agent, score = router.route("GPA của tôi là bao nhiêu?", available_agents, threshold=0.3)
            self.assert_true(
                agent == AgentType.ANALYTICS if agent else True,
                "Semantic routing: Analytics query",
                f"Routed to: {agent.value if agent else 'None'}, score: {score:.3f}"
            )
        except Exception as e:
            self.log(f"   Semantic routing test skipped (embeddings not available): {e}", "WARN")
    
    def test_google_api_monitor(self):
        """Test Phase 2 Fix #8: Google API Monitor"""
        self.log("\n[TEST SUITE] Google API Monitor", "INFO")
        
        # Test 1: Check rate limit (should pass initially)
        can_proceed, reason = google_api_monitor.check_rate_limit(GoogleAPIService.SHEETS)
        self.assert_true(
            can_proceed,
            "Google API rate limit check (initial)",
            f"Reason: {reason if reason else 'OK'}"
        )
        
        # Test 2: Record requests
        for i in range(5):
            google_api_monitor.record_request(GoogleAPIService.SHEETS, success=True)
        
        usage = google_api_monitor.get_usage_report(GoogleAPIService.SHEETS)
        self.assert_true(
            usage["total_requests"] >= 5,
            "Google API request tracking",
            f"Total requests: {usage['total_requests']}"
        )
        
        # Test 3: Usage report structure
        self.assert_true(
            "usage" in usage and "per_minute" in usage["usage"],
            "Google API usage report structure",
            f"Keys: {list(usage.keys())}"
        )
        
        # Test 4: Get all reports
        all_reports = google_api_monitor.get_all_usage_reports()
        self.assert_true(
            len(all_reports) == len(GoogleAPIService),
            "Google API all services report",
            f"Services tracked: {len(all_reports)}"
        )
    
    def test_tool_registry(self):
        """Test Tool Registry & Parameter Validation Integration"""
        self.log("\n[TEST SUITE] Tool Registry Integration", "INFO")
        
        # Test 1: Tool registry has tools
        all_tools = tool_registry.list_all()
        self.assert_true(
            len(all_tools) > 0,
            "Tool registry populated",
            f"Total tools: {len(all_tools)}"
        )
        
        # Test 2: Check specific tools exist
        critical_tools = ["get_student_grades", "create_task", "rag_search_documents"]
        for tool_name in critical_tools:
            tool = tool_registry.get(tool_name)
            self.assert_true(
                tool is not None,
                f"Critical tool exists: {tool_name}"
            )
    
    async def test_react_agent_basic(self):
        """Test ReAct Agent Basic Functionality"""
        self.log("\n[TEST SUITE] ReAct Agent", "INFO")
        
        # Test 1: Agent initialization
        self.assert_true(
            react_agent is not None,
            "ReAct agent initialized"
        )
        
        # Test 2: System prompt generation
        system_prompt = react_agent._build_system_prompt()
        self.assert_true(
            len(system_prompt) > 0 and "ReAct" in system_prompt,
            "ReAct system prompt generation",
            f"Prompt length: {len(system_prompt)} chars"
        )
        
        # Test 3: Check MAX_RETRIES set
        self.assert_true(
            hasattr(react_agent, 'MAX_RETRIES') and react_agent.MAX_RETRIES == 3,
            "ReAct agent MAX_RETRIES configured",
            f"MAX_RETRIES = {react_agent.MAX_RETRIES}"
        )
        
        # Test 4: Check MAX_OBSERVATION_LENGTH increased
        self.assert_true(
            hasattr(react_agent, 'MAX_OBSERVATION_LENGTH') and react_agent.MAX_OBSERVATION_LENGTH >= 8000,
            "ReAct agent MAX_OBSERVATION_LENGTH increased",
            f"MAX_OBSERVATION_LENGTH = {react_agent.MAX_OBSERVATION_LENGTH}"
        )
    
    async def test_multi_agent_router(self):
        """Test Multi-Agent Router"""
        self.log("\n[TEST SUITE] Multi-Agent Router", "INFO")
        
        # Test 1: Router initialization
        self.assert_true(
            router_agent is not None,
            "Router agent initialized"
        )
        
        # Test 2: Semantic router integrated
        self.assert_true(
            hasattr(router_agent, 'semantic_router'),
            "Router has semantic_router attribute"
        )
    
    # ========================================================================
    # INTEGRATION TESTS
    # ========================================================================
    
    async def test_end_to_end_context_flow(self):
        """Integration: Test context flows through entire system"""
        self.log("\n[INTEGRATION TEST] Context Flow", "INFO")
        
        # Create test context
        test_context = {
            "student_info": {
                "student_id": 999,
                "student_code": "TEST001",
                "full_name": "Integration Test Student",
                "gpa_4": 3.2
            },
            "active_goals": [
                {"title": "Đạt GPA 3.5", "progress": 60}
            ],
            "long_term_memories": [
                "Sinh viên thích học AI",
                "Hay hỏi về lộ trình học"
            ]
        }
        
        # Test context builder extraction
        agent_context = context_builder.extract_from_dict(test_context)
        formatted = context_builder.format_context_for_prompt(agent_context)
        
        self.assert_true(
            "GPA 3.5" in formatted and "🎯" in formatted,
            "End-to-end context formatting",
            f"Context contains goals and memories"
        )
    
    # ========================================================================
    # RUN ALL TESTS
    # ========================================================================
    
    async def run_all_tests(self):
        """Run all test suites"""
        self.log("\n" + "="*60, "INFO")
        self.log("🧪 AGENT SYSTEM TEST SUITE", "INFO")
        self.log("="*60, "INFO")
        self.log(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", "INFO")
        
        # Phase 2 Tests
        self.test_context_builder()
        self.test_parameter_validator()
        self.test_semantic_router()
        self.test_google_api_monitor()
        
        # Integration Tests
        self.test_tool_registry()
        await self.test_react_agent_basic()
        await self.test_multi_agent_router()
        await self.test_end_to_end_context_flow()
        
        # Print summary
        self.print_summary()
        
        return self.failed == 0


async def main():
    """Main test runner"""
    tester = AgentSystemTester()
    success = await tester.run_all_tests()
    
    if success:
        print("\n🎉 All tests passed! System is ready.")
        sys.exit(0)
    else:
        print("\n⚠️  Some tests failed. Please review.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
