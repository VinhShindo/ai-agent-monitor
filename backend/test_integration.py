"""
Integration Test Suite for AI Agent System
Tests end-to-end workflows with database
"""
import asyncio
import sys
from typing import Dict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.database import SessionLocal
from app.services.multi_agent_system import multi_agent_orchestrator
from app.services.task_runner import task_runner
from app.models.student import Student


class IntegrationTester:
    """Integration tests with real database"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.db = None
    
    def setup(self):
        """Setup database connection"""
        self.db = SessionLocal()
        print("✅ Database connection established")
    
    def teardown(self):
        """Cleanup"""
        if self.db:
            self.db.close()
        print("✅ Database connection closed")
    
    def log(self, message: str, level: str = "INFO"):
        """Log message with color"""
        colors = {
            "INFO": "\033[94m",
            "PASS": "\033[92m",
            "FAIL": "\033[91m",
        }
        reset = "\033[0m"
        print(f"{colors.get(level, '')}{message}{reset}")
    
    async def test_agent_routing_workflow(self):
        """Test: User message → Router → Specialized Agent → Response"""
        self.log("\n[INTEGRATION TEST] Agent Routing Workflow", "INFO")
        
        test_queries = [
            ("GPA của tôi là bao nhiêu?", "analytics"),
            ("Tài liệu lập trình Python", "rag"),
            ("Đăng ký môn học kỳ tới", "academic"),
        ]
        
        for query, expected_agent_type in test_queries:
            try:
                # Test with mock student context
                test_context = {
                    "student_info": {
                        "student_id": 1,
                        "student_code": "20210001",
                        "full_name": "Test Student"
                    }
                }
                
                # Route to agent (without actually running - we don't have real DB data)
                router = multi_agent_orchestrator.router
                detected_agent = await router.classify_intent(query, test_context)
                
                success = detected_agent.value == expected_agent_type
                
                if success:
                    self.passed += 1
                    self.log(f"✅ PASS: '{query}' → {detected_agent.value} (expected: {expected_agent_type})", "PASS")
                else:
                    self.failed += 1
                    self.log(f"❌ FAIL: '{query}' → {detected_agent.value} (expected: {expected_agent_type})", "FAIL")
            
            except Exception as e:
                self.failed += 1
                self.log(f"❌ ERROR: {query} - {str(e)}", "FAIL")
    
    async def test_task_creation_workflow(self):
        """Test: Create task → Save to DB → Task Runner picks up"""
        self.log("\n[INTEGRATION TEST] Task Creation Workflow", "INFO")
        
        try:
            from app.services.task_orchestrator import TaskOrchestrator
            from app.models.task import TaskType, TaskPriority
            
            orchestrator = TaskOrchestrator(self.db)
            
            # Create test task
            task = orchestrator.create_task(
                owner_id=1,
                task_type=TaskType.TU_VAN_CHUNG,
                title="Integration Test Task",
                description="Test task for integration testing",
                priority=TaskPriority.MEDIUM
            )
            
            if task and task.id:
                self.passed += 1
                self.log(f"✅ PASS: Task created with ID {task.id}", "PASS")
                
                # Cleanup task
                self.db.delete(task)
                self.db.commit()
            else:
                self.failed += 1
                self.log(f"❌ FAIL: Task creation returned None", "FAIL")
        
        except Exception as e:
            self.failed += 1
            self.log(f"❌ ERROR: Task creation failed - {str(e)}", "FAIL")
    
    async def test_context_builder_with_db(self):
        """Test: Load student from DB → Build context → Format for agent"""
        self.log("\n[INTEGRATION TEST] Context Builder with DB", "INFO")
        
        try:
            # Try to get first student from DB
            student = self.db.query(Student).first()
            
            if student:
                from app.services.context_builder import context_builder
                
                context_dict = {
                    "student_info": {
                        "student_id": student.id,
                        "student_code": student.student_code,
                        "full_name": student.full_name,
                        "major": student.major if hasattr(student, 'major') else "N/A"
                    }
                }
                
                agent_context = context_builder.extract_from_dict(context_dict)
                formatted = context_builder.format_context_for_prompt(agent_context)
                
                if student.student_code in formatted:
                    self.passed += 1
                    self.log(f"✅ PASS: Context built for student {student.student_code}", "PASS")
                else:
                    self.failed += 1
                    self.log(f"❌ FAIL: Context missing student code", "FAIL")
            else:
                self.log("⚠️  SKIP: No students in database", "INFO")
        
        except Exception as e:
            self.failed += 1
            self.log(f"❌ ERROR: Context building failed - {str(e)}", "FAIL")
    
    async def test_google_api_monitoring_workflow(self):
        """Test: Simulate API call → Monitor tracks → Usage reported"""
        self.log("\n[INTEGRATION TEST] Google API Monitoring", "INFO")
        
        try:
            from app.services.google_api_monitor import google_api_monitor, GoogleAPIService
            
            # Record test requests
            for i in range(3):
                google_api_monitor.record_request(GoogleAPIService.SHEETS, success=True)
            
            # Get usage report
            report = google_api_monitor.get_usage_report(GoogleAPIService.SHEETS)
            
            if report["total_requests"] >= 3:
                self.passed += 1
                self.log(f"✅ PASS: Monitoring tracked {report['total_requests']} requests", "PASS")
            else:
                self.failed += 1
                self.log(f"❌ FAIL: Expected >= 3 requests, got {report['total_requests']}", "FAIL")
        
        except Exception as e:
            self.failed += 1
            self.log(f"❌ ERROR: Monitoring test failed - {str(e)}", "FAIL")
    
    def print_summary(self):
        """Print test summary"""
        total = self.passed + self.failed
        pass_rate = (self.passed / total * 100) if total > 0 else 0
        
        self.log("\n" + "="*60, "INFO")
        self.log("INTEGRATION TEST SUMMARY", "INFO")
        self.log("="*60, "INFO")
        self.log(f"Total: {total}, Passed: {self.passed}, Failed: {self.failed}", "INFO")
        self.log(f"Pass Rate: {pass_rate:.1f}%", "PASS" if pass_rate >= 80 else "FAIL")
        self.log("="*60 + "\n", "INFO")
    
    async def run_all_tests(self):
        """Run all integration tests"""
        self.log("\n" + "="*60, "INFO")
        self.log("🧪 INTEGRATION TEST SUITE", "INFO")
        self.log("="*60, "INFO")
        
        self.setup()
        
        try:
            await self.test_agent_routing_workflow()
            await self.test_task_creation_workflow()
            await self.test_context_builder_with_db()
            await self.test_google_api_monitoring_workflow()
        finally:
            self.teardown()
        
        self.print_summary()
        
        return self.failed == 0


async def main():
    """Main test runner"""
    tester = IntegrationTester()
    success = await tester.run_all_tests()
    
    if success:
        print("\n🎉 All integration tests passed!")
        sys.exit(0)
    else:
        print("\n⚠️  Some integration tests failed.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
