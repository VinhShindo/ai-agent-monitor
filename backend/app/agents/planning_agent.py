"""
Planning Agent - Lập kế hoạch và thực thi nhiều bước
Tích hợp Chain-of-Thought và Task Decomposition
"""
import json
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass, field

from app.services.openrouter_ai import openrouter_service
from app.agents.langgraph_react_agent import ReActAgent
from app.agents.types import AgentTrace
from app.services.agent_tools import tool_registry

logger = logging.getLogger(__name__)


@dataclass
class PlanStep:
    """Một bước trong kế hoạch"""
    step_number: int
    description: str
    completed: bool = False
    result: Optional[str] = None
    agent_trace: Optional[AgentTrace] = None


@dataclass
class Plan:
    """Kế hoạch đầy đủ để giải quyết task phức tạp"""
    goal: str
    steps: List[PlanStep] = field(default_factory=list)
    completed_steps: int = 0
    final_synthesis: Optional[str] = None
    
    def add_step(self, step: PlanStep):
        self.steps.append(step)
    
    def mark_step_completed(self, step_number: int, result: str, trace: Optional[AgentTrace] = None):
        for step in self.steps:
            if step.step_number == step_number:
                step.completed = True
                step.result = result
                step.agent_trace = trace
                self.completed_steps += 1
                break
    
    def get_next_step(self) -> Optional[PlanStep]:
        for step in self.steps:
            if not step.completed:
                return step
        return None
    
    def is_complete(self) -> bool:
        return all(step.completed for step in self.steps)


class PlanningAgent:
    """
    Planning Agent có khả năng:
    1. Phân tích task phức tạp thành các bước nhỏ
    2. Lập kế hoạch thực thi
    3. Điều phối ReAct agents để thực hiện từng bước
    4. Tổng hợp kết quả cuối cùng
    """
    
    MAX_STEPS = 5
    READ_ONLY_TOOL_NAMES = {
        "query_student_grades",
        "query_student_schedule",
        "query_available_courses",
        "query_student_info",
        "web_search_duckduckgo",
        "huggingface_search_models",
        "rag_search_documents",
        "calculate_credits_remaining",
        "calculate_gpa_prediction",
        "predict_course_outcome",
        "analyze_grade_trend",
        "degree_audit_check_progress",
        "degree_audit_get_eligible_courses",
        "generate_registration_options",
        "generate_quiz",
        "create_flashcards",
        "get_team_report",
        "generate_cohort_report",
        "identify_at_risk_students",
    }
    
    def __init__(self):
        self.llm = openrouter_service
        self.read_only_tools = [
            tool for tool in tool_registry.list_all()
            if tool.name in self.READ_ONLY_TOOL_NAMES
        ]
        self.react_agent = ReActAgent(tools=self.read_only_tools)

    def _get_read_only_tool_descriptions(self) -> str:
        """Render only safe planning tools for decomposition prompt."""
        if not self.read_only_tools:
            return "- (Không có tool read-only khả dụng trong phiên hiện tại)"

        descriptions = []
        for tool in self.read_only_tools:
            params = ", ".join([f"{p.name}: {p.type}" for p in tool.parameters])
            descriptions.append(f"- {tool.name}({params}): {tool.description}")
        return "\n".join(descriptions)
    
    async def decompose_task(self, query: str, context: Dict) -> Plan:
        """
        Phân tích task phức tạp thành các bước thực thi
        Sử dụng Chain-of-Thought reasoning
        """
        
        student_info = context.get("student_info", {})
        context_str = ""
        if student_info:
            context_str = f"""
Thông tin người dùng:
- Mã SV: {student_info.get('student_code')}
- Ngành: {student_info.get('major')}
- GPA: {student_info.get('gpa_4')}/4.0
- Tín chỉ: {student_info.get('credits_earned')}/{student_info.get('credits_required')}
"""
        
        # Planning mode in advisory chat only exposes read-only tools.
        tools_desc = self._get_read_only_tool_descriptions()
        
        prompt = f"""Bạn là một Planning Agent thông minh. Nhiệm vụ của bạn là phân tích câu hỏi phức tạp thành các bước thực thi cụ thể.
{context_str}

TOOLS KHẢ DỤNG:
{tools_desc}

CÂU HỎI/YÊU CẦU:
{query}

Hãy phân tích và lập kế hoạch theo format JSON:
{{
  "reasoning": "Phân tích tại sao cần nhiều bước và logic tổng thể",
  "steps": [
    {{
      "step": 1,
      "description": "Mô tả cụ thể bước này cần làm gì",
      "rationale": "Tại sao bước này cần thiết"
    }},
    ...
  ]
}}

QUY TẮC:
1. Chỉ tạo kế hoạch khi thực sự cần nhiều bước (ví dụ: so sánh, phân tích đa chiều, dự đoán phức tạp)
2. Mỗi bước phải rõ ràng, có thể thực thi độc lập
3. Tối đa {self.MAX_STEPS} bước
4. Nếu câu hỏi đơn giản, trả về 1 bước duy nhất

Trả lời bằng JSON thuần, không markdown."""

        try:
            response = await self.llm.generate_content(prompt)
            
            # Parse JSON response
            response = response.strip()
            if response.startswith('```'):
                # Remove markdown code blocks
                response = response.split('```')[1]
                if response.startswith('json'):
                    response = response[4:]
            
            plan_data = json.loads(response.strip())
            
            # Create Plan object
            plan = Plan(goal=query)
            
            for step_data in plan_data.get("steps", []):
                step = PlanStep(
                    step_number=step_data.get("step", len(plan.steps) + 1),
                    description=step_data.get("description", "")
                )
                plan.add_step(step)
            
            logger.info(f"Created plan with {len(plan.steps)} steps for: {query[:50]}...")
            return plan
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse plan JSON: {e}")
            # Fallback: single step plan
            plan = Plan(goal=query)
            plan.add_step(PlanStep(step_number=1, description=query))
            return plan
        except Exception as e:
            logger.error(f"Planning error: {e}")
            plan = Plan(goal=query)
            plan.add_step(PlanStep(step_number=1, description=query))
            return plan
    
    async def execute_plan(self, plan: Plan, context: Dict) -> Plan:
        """
        Thực thi từng bước trong kế hoạch bằng ReAct agent sử dụng chung State messages
        """
        
        accumulated_results = []
        # Create a single list of messages that persists across steps to maintain perfect Context!
        shared_messages = self.react_agent._build_initial_messages(f"[KẾ HOẠCH TỔNG THỂ]: {plan.goal}", context)
        
        while not plan.is_complete():
            next_step = plan.get_next_step()
            if not next_step:
                break
            
            logger.info(f"Executing plan step {next_step.step_number}: {next_step.description[:50]}...")
            
            # Execute step using ReAct agent natively handling tools + passing shared memory
            try:
                trace = await self.react_agent.run(
                    next_step.description, 
                    context, 
                    shared_messages=shared_messages
                )
                
                if trace.success:
                    result = trace.final_answer or "Completed"
                    plan.mark_step_completed(next_step.step_number, result, trace)
                    accumulated_results.append({
                        "step": next_step.step_number,
                        "description": next_step.description,
                        "result": result
                    })
                else:
                    error_msg = trace.error or "Failed to execute step"
                    logger.warning(f"Step {next_step.step_number} failed: {error_msg}")
                    plan.mark_step_completed(
                        next_step.step_number,
                        f"Không thể hoàn thành: {error_msg}",
                        trace
                    )
                    # Continue with remaining steps
            
            except Exception as e:
                logger.error(f"Error executing step {next_step.step_number}: {e}")
                plan.mark_step_completed(
                    next_step.step_number,
                    f"Lỗi khi thực hiện: {str(e)}"
                )
        
        return plan
    
    async def synthesize_results(self, plan: Plan, context: Dict) -> str:
        """
        Tổng hợp kết quả từ tất cả các bước thành câu trả lời cuối cùng
        """
        
        if len(plan.steps) == 1:
            # Single step, return direct result
            return plan.steps[0].result or "Không có kết quả"
        
        # Multiple steps, synthesize
        steps_summary = ""
        for step in plan.steps:
            steps_summary += f"\nBước {step.step_number}: {step.description}\n"
            steps_summary += f"Kết quả: {step.result or 'Chưa hoàn thành'}\n"
        
        prompt = f"""Bạn là AI Assistant tổng hợp thông tin.

MỤC TIÊU BAN ĐẦU:
{plan.goal}

CÁC BƯỚC ĐÃ THỰC HIỆN:
{steps_summary}

Hãy tổng hợp các kết quả trên thành một câu trả lời hoàn chỉnh, mạch lạc cho người dùng.

YÊU CẦU:
1. Trả lời đầy đủ câu hỏi ban đầu
2. Kết hợp thông tin từ tất cả các bước
3. Trình bày rõ ràng, dễ hiểu
4. Nếu có số liệu, trình bày cụ thể
5. Kết thúc với lời khuyên/gợi ý nếu phù hợp

Trả lời bằng tiếng Việt."""

        try:
            synthesis = await self.llm.generate_content(prompt)
            plan.final_synthesis = synthesis
            return synthesis
        except Exception as e:
            logger.error(f"Synthesis error: {e}")
            # Fallback: simple concatenation
            result = f"Kết quả tổng hợp:\n\n"
            for i, step in enumerate(plan.steps, 1):
                result += f"{i}. {step.result}\n\n"
            return result
    
    async def solve(self, query: str, context: Dict, include_trace: bool = False) -> Dict:
        """
        Main method: Giải quyết task phức tạp với planning
        
        Args:
            query: Câu hỏi/yêu cầu của người dùng
            context: Context bao gồm student_info, etc.
            include_trace: Có bao gồm chi tiết quá trình trong response không
        
        Returns:
            Dict với response, plan (optional), success status
        """
        
        try:
            # Step 1: Decompose into plan
            plan = await self.decompose_task(query, context)
            
            # Check if planning is needed (more than 1 step)
            if len(plan.steps) <= 1:
                # Simple query, use direct ReAct
                trace = await self.react_agent.run(query, context)
                return {
                    "response": trace.final_answer or "Không thể trả lời",
                    "success": trace.success,
                    "method": "direct_react",
                    "trace": trace.to_dict() if include_trace else None
                }
            
            # Step 2: Execute plan
            plan = await self.execute_plan(plan, context)
            
            # Step 3: Synthesize results
            final_response = await self.synthesize_results(plan, context)
            
            # Add plan trace if requested
            response_dict = {
                "response": final_response,
                "success": plan.is_complete(),
                "method": "planning",
                "steps_completed": plan.completed_steps,
                "total_steps": len(plan.steps)
            }
            
            if include_trace:
                response_dict["plan"] = {
                    "goal": plan.goal,
                    "steps": [
                        {
                            "step": s.step_number,
                            "description": s.description,
                            "completed": s.completed,
                            "result": s.result
                        }
                        for s in plan.steps
                    ]
                }
            
            return response_dict
            
        except Exception as e:
            logger.error(f"Planning agent solve error: {e}")
            return {
                "response": f"Xin lỗi, có lỗi khi xử lý: {str(e)}",
                "success": False,
                "method": "error"
            }


# Global instance
planning_agent = PlanningAgent()
