"""LangGraph-powered ReAct agent with streaming tool execution events."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional

from app.agents.types import AgentStep, AgentTrace, ReActGraphState
from app.services.agent_tools import Tool, tool_registry
from app.services.context_builder import context_builder
from app.services.openrouter_ai import openrouter_service

logger = logging.getLogger(__name__)

try:
    from langgraph.graph import END, START, StateGraph

    HAS_LANGGRAPH = True
except Exception:
    END = "__end__"  # type: ignore[assignment]
    START = "__start__"  # type: ignore[assignment]
    StateGraph = None  # type: ignore[assignment]
    HAS_LANGGRAPH = False


class ReActAgent:
    """
    Tool-calling ReAct executor.

    When LangGraph is available, it runs a compiled StateGraph loop:
    LLM node -> Tool node -> LLM node ... -> Finalize node.
    """

    MAX_ITERATIONS = 5
    MAX_OBSERVATION_LENGTH = 8000
    MAX_RETRIES = 3
    DEFAULT_TOOL_TIMEOUT_SECONDS = 25.0
    MAX_REPEAT_SAME_TOOL_CALL = 3
    MAX_REPEAT_SAME_SIDE_EFFECT_CALL = 1
    SIDE_EFFECT_TOOL_NAMES = {
        "execute_enrollment",
        "drop_course",
        "google_create_doc",
        "google_create_sheet",
        "google_create_presentation",
        "google_create_calendar_event",
        "google_send_email",
        "send_zalo_notification",
        "send_enrollment_confirmation_zalo",
        "send_teams_notification",
        "send_enrollment_confirmation_teams",
    }
    SIDE_EFFECT_APPROVAL_STATES = {"approved", "auto_approved", "manual_override"}
    TRUSTED_SIDE_EFFECT_SOURCES = {"task_runner", "plan_executor_worker"}

    def __init__(self, tools: Optional[List[Tool]] = None):
        self.tools = tools if tools is not None else tool_registry.list_all()
        self.tool_map = {tool.name: tool for tool in self.tools}
        self.llm = openrouter_service

        # API-compatible tool specs for OpenAI/OpenRouter tool calling.
        self.api_tools = [tool.to_openai_function() for tool in self.tools]

        self._context: Dict[str, Any] = {}
        self._current_student_id: Optional[int] = None
        self._graph = self._build_graph() if HAS_LANGGRAPH else None

        if not HAS_LANGGRAPH:
            logger.warning("LangGraph is not installed. Falling back to legacy loop.")

    def _build_system_prompt(self) -> str:
        return """Ban la tro ly AI hoc vu cua Truong Dai hoc Dai Nam (DNU). Ban ho tro sinh vien, giang vien va can bo trong cac van de hoc tap, quan ly hoc vu va thong tin nha truong.

HUONG DAN CO BAN:
1. LUON su dung cac cong cu (tools) duoc cung cap de tra cuu thong tin chinh xac. Khong suy doan neu thieu thong tin.
2. Tra loi truc tiep va day du dua tren du lieu cong cu tra ve.
3. Neu phai giai quyet van de bang cong cu, hay goi tool thay vi tu tra loi.
4. Moi thong tin thoi gian thuc ve lich hoc, diem thi, dang ky hoc phan deu can xac minh thong qua tool.
5. Dinh dang output gon gang, nhan manh thong tin quan trong.
"""

    def _prepare_runtime_context(self, context: Dict[str, Any]) -> None:
        self._context = context
        self._current_student_id = context.get("student_info", {}).get("student_id") or context.get("user_id")
        tool_registry._current_student_id = self._current_student_id

    @staticmethod
    def _tool_signature(tool_name: Optional[str], tool_input: Dict[str, Any]) -> str:
        """Build a stable signature for duplicate-call detection."""
        normalized = {k: v for k, v in (tool_input or {}).items() if k != "context"}
        try:
            payload = json.dumps(normalized, ensure_ascii=False, sort_keys=True, default=str)
        except Exception:
            payload = str(normalized)
        return f"{tool_name or 'unknown'}::{payload}"

    def _resolve_tool_timeout(self, runtime_context: Optional[Dict[str, Any]]) -> float:
        """Resolve per-request tool timeout with safe bounds."""
        timeout = self.DEFAULT_TOOL_TIMEOUT_SECONDS
        if not isinstance(runtime_context, dict):
            return timeout

        raw_timeout = runtime_context.get("tool_timeout_seconds")
        if raw_timeout is None:
            agent_options = runtime_context.get("agent_options")
            if isinstance(agent_options, dict):
                raw_timeout = agent_options.get("tool_timeout_seconds")

        if raw_timeout is None:
            return timeout

        try:
            timeout = float(raw_timeout)
        except (TypeError, ValueError):
            return self.DEFAULT_TOOL_TIMEOUT_SECONDS

        return min(max(timeout, 3.0), 120.0)

    def _augment_tool_input_for_execution(
        self,
        tool_name: Optional[str],
        tool_input: Dict[str, Any],
        runtime_context: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Inject trusted execution metadata into tool input when available."""
        effective_input = dict(tool_input or {})
        if not isinstance(runtime_context, dict):
            return effective_input

        execution_context = runtime_context.get("agent_execution")
        if not isinstance(execution_context, dict):
            return effective_input

        # Preserve task linkage for audited write actions.
        if tool_name == "execute_enrollment" and "task_id" not in effective_input:
            task_id = execution_context.get("task_id")
            if task_id is not None:
                effective_input["task_id"] = task_id

        return effective_input

    def _validate_side_effect_execution(
        self,
        tool_name: Optional[str],
        runtime_context: Optional[Dict[str, Any]],
    ) -> Optional[str]:
        """Block write/action tools unless request context confirms approved execution."""
        if tool_name not in self.SIDE_EFFECT_TOOL_NAMES:
            return None

        context_dict = runtime_context if isinstance(runtime_context, dict) else {}
        execution_context = context_dict.get("agent_execution")

        if isinstance(execution_context, dict):
            source = str(execution_context.get("source") or "").strip().lower()
            approval_state = str(execution_context.get("approval_state") or "").strip().lower()
            allow_side_effect = bool(execution_context.get("allow_side_effect_tools"))
            has_execution_reference = any(
                execution_context.get(key) is not None
                for key in ("task_id", "plan_id", "execution_id")
            )

            if (
                allow_side_effect
                and source in self.TRUSTED_SIDE_EFFECT_SOURCES
                and has_execution_reference
                and approval_state in self.SIDE_EFFECT_APPROVAL_STATES
            ):
                return None

        # Backward-compatible override for older internal callers.
        legacy_allow = bool(context_dict.get("allow_side_effect_tools"))
        legacy_approved = bool(context_dict.get("approved_task_execution"))
        legacy_task_id = context_dict.get("task_id")
        if legacy_allow and legacy_approved and legacy_task_id is not None:
            return None

        return (
            f"side-effect tool '{tool_name}' requires approved execution context. "
            "Hay tao task va cho phe duyet truoc khi thuc hien hanh dong nay."
        )

    def _check_tool_call_guard(
        self,
        tool_name: Optional[str],
        tool_input: Dict[str, Any],
        tool_call_history: Dict[str, int],
        runtime_context: Optional[Dict[str, Any]] = None,
    ) -> Optional[str]:
        """Return guard error string when repeated calls should be blocked."""
        side_effect_guard_error = self._validate_side_effect_execution(tool_name, runtime_context)
        if side_effect_guard_error:
            return side_effect_guard_error

        signature = self._tool_signature(tool_name, tool_input)
        previous_count = tool_call_history.get(signature, 0)
        tool_call_history[signature] = previous_count + 1

        if tool_name in self.SIDE_EFFECT_TOOL_NAMES and previous_count >= self.MAX_REPEAT_SAME_SIDE_EFFECT_CALL:
            return (
                f"duplicate side-effect tool call blocked for safety: {tool_name}. "
                "Hay doi nguoi dung xac nhan lai hoac chon hanh dong khac."
            )

        if previous_count >= self.MAX_REPEAT_SAME_TOOL_CALL:
            return (
                f"repeated tool loop detected for {tool_name}. "
                "Dung lap lai cung mot tool voi cung tham so."
            )

        return None

    def _build_initial_messages(self, query: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Create initial model messages with conversation and memory context."""
        agent_context = context_builder.extract_from_dict(context)
        context_str = context_builder.format_context_for_prompt(
            agent_context,
            include_goals=True,
            include_memory=True,
            include_summary=True,
            include_history=True,
        )

        messages: List[Dict[str, Any]] = [{"role": "system", "content": self._build_system_prompt()}]
        if context_str:
            messages.append(
                {
                    "role": "user",
                    "content": f"[System context and conversation history]\n{context_str}",
                }
            )
        messages.append({"role": "user", "content": f"[Direct user request]\n{query}"})
        return messages

    async def _execute_tool(
        self,
        tool_name: Optional[str],
        tool_input: Dict[str, Any],
        trace: AgentTrace,
        context: Optional[Dict[str, Any]] = None,
        retry_count: int = 0,
    ) -> tuple[str, Optional[str]]:
        """Execute one tool call and normalize observation payload."""
        if not tool_name or tool_name not in self.tool_map:
            return f"ERROR: invalid tool '{tool_name}'", None

        tool = self.tool_map[tool_name]
        timeout_seconds = self.DEFAULT_TOOL_TIMEOUT_SECONDS
        try:
            runtime_context = context if context is not None else self._context
            effective_tool_input = self._augment_tool_input_for_execution(tool_name, tool_input, runtime_context)
            logger.info("Executing tool %s with input: %s", tool_name, effective_tool_input)
            execute_input = dict(effective_tool_input)
            if runtime_context:
                execute_input["context"] = runtime_context

            timeout_seconds = self._resolve_tool_timeout(runtime_context)
            result = await asyncio.wait_for(tool.execute(**execute_input), timeout=timeout_seconds)
            if not result.get("success"):
                return f"ERROR: {result.get('error', 'Unknown error')}", None

            if tool_name == "create_task" and result.get("result", {}).get("task_id"):
                trace.created_tasks.append(result["result"]["task_id"])

            raw_result = result["result"]
            if isinstance(raw_result, dict):
                cleaned_result = {k: v for k, v in raw_result.items() if not k.endswith("_template")}
            else:
                cleaned_result = raw_result

            observation_full = json.dumps(cleaned_result, ensure_ascii=False, indent=2)
            observation = observation_full
            if len(observation) > self.MAX_OBSERVATION_LENGTH:
                keep_start = int(self.MAX_OBSERVATION_LENGTH * 0.6)
                keep_end = int(self.MAX_OBSERVATION_LENGTH * 0.2)
                observation = (
                    observation[:keep_start]
                    + "\n\n... [MIDDLE TRUNCATED] ...\n\n"
                    + observation[-keep_end:]
                )

            return observation, observation_full

        except asyncio.TimeoutError:
            error_msg = f"Tool '{tool_name}' timed out after {timeout_seconds:.1f}s"
            logger.error("Error executing tool %s: %s", tool_name, error_msg)

            if retry_count < self.MAX_RETRIES:
                await asyncio.sleep(2**retry_count)
                return await self._execute_tool(
                    tool_name=tool_name,
                    tool_input=tool_input,
                    trace=trace,
                    context=context,
                    retry_count=retry_count + 1,
                )

            return f"ERROR: {error_msg}", None

        except Exception as exc:
            error_msg = str(exc)
            logger.error("Error executing tool %s: %s", tool_name, error_msg)

            is_retryable = any(
                keyword in error_msg.lower()
                for keyword in ["timeout", "connection", "network", "rate limit", "quota", "unavailable"]
            )

            if is_retryable and retry_count < self.MAX_RETRIES:
                await asyncio.sleep(2**retry_count)
                return await self._execute_tool(
                    tool_name=tool_name,
                    tool_input=tool_input,
                    trace=trace,
                    context=context,
                    retry_count=retry_count + 1,
                )

            return f"ERROR: {error_msg}", None

    def _build_graph(self):
        """Build the LangGraph state machine for iterative tool calling."""
        builder = StateGraph(ReActGraphState)

        builder.add_node("llm", self._llm_node)
        builder.add_node("tools", self._tools_node)
        builder.add_node("finalize", self._finalize_node)
        builder.add_node("max_iterations", self._max_iterations_node)

        builder.add_edge(START, "llm")
        builder.add_conditional_edges(
            "llm",
            self._route_after_llm,
            {
                "tools": "tools",
                "finalize": "finalize",
                "max_iterations": "max_iterations",
            },
        )
        builder.add_conditional_edges(
            "tools",
            self._route_after_tools,
            {
                "llm": "llm",
                "max_iterations": "max_iterations",
            },
        )
        builder.add_edge("finalize", END)
        builder.add_edge("max_iterations", END)

        return builder.compile()

    async def _llm_node(self, state: ReActGraphState) -> ReActGraphState:
        """Call model once and emit thought/tool-call intents."""
        messages = list(state.get("messages", []))
        iteration = state.get("iteration", 0) + 1
        max_iterations = state.get("max_iterations", self.MAX_ITERATIONS)
        model_preference = state.get("model_preference", "fast")

        stream_events: List[Dict[str, Any]] = [
            {"type": "iteration_start", "iteration": iteration, "max_iterations": max_iterations}
        ]

        try:
            response_dict = await self.llm._make_request(
                messages=messages,
                temperature=0.7,
                max_tokens=2500,
                model_preference=model_preference,
                tools=self.api_tools,
                tool_choice="auto",
            )

            if isinstance(response_dict, dict):
                message = response_dict
            else:
                message = {"role": "assistant", "content": str(response_dict)}

            thought = message.get("content", "") or ""
            if thought:
                stream_events.append({"type": "thought", "content": thought, "iteration": iteration})

            tool_calls = message.get("tool_calls", []) or []
            messages.append(message)

            return {
                "messages": messages,
                "iteration": iteration,
                "current_message": message,
                "tool_calls": tool_calls,
                "stream_events": stream_events,
            }

        except Exception as exc:
            error_msg = str(exc)
            stream_events.append({"type": "error", "message": error_msg})
            return {
                "iteration": iteration,
                "error": error_msg,
                "tool_calls": [],
                "stream_events": stream_events,
            }

    def _route_after_llm(self, state: ReActGraphState) -> str:
        """Decide whether to execute tools, finalize, or stop on max iterations."""
        if state.get("error"):
            return "finalize"

        tool_calls = state.get("tool_calls", []) or []
        if not tool_calls:
            return "finalize"

        return "tools"

    def _route_after_tools(self, state: ReActGraphState) -> str:
        """Route back to LLM unless max iteration budget has been consumed."""
        if state.get("iteration", 0) >= state.get("max_iterations", self.MAX_ITERATIONS):
            return "max_iterations"
        return "llm"

    async def _tools_node(self, state: ReActGraphState) -> ReActGraphState:
        """Execute tool calls and append tool observations back into messages."""
        trace = state.get("trace") or AgentTrace()
        messages = list(state.get("messages", []))
        tool_calls = state.get("tool_calls", []) or []
        tool_call_history = dict(state.get("tool_call_history", {}))
        iteration = state.get("iteration", 1)
        context = state.get("context", {})

        stream_events: List[Dict[str, Any]] = []

        for call in tool_calls:
            function_call = call.get("function", {})
            action = function_call.get("name")
            try:
                action_input = json.loads(function_call.get("arguments", "{}"))
            except Exception:
                action_input = {}
            effective_action_input = self._augment_tool_input_for_execution(action, action_input, context)

            step = AgentStep(
                step_number=iteration,
                thought=(state.get("current_message", {}) or {}).get("content", "") or "",
                action=action,
                action_input=effective_action_input,
            )
            trace.add_step(step)

            stream_events.append(
                {
                    "type": "action",
                    "tool": action,
                    "input": effective_action_input,
                    "iteration": iteration,
                }
            )

            guard_error = self._check_tool_call_guard(
                action,
                effective_action_input,
                tool_call_history,
                runtime_context=context,
            )
            if guard_error:
                observation = f"ERROR: {guard_error}"
                observation_full = observation
                stream_events.append(
                    {
                        "type": "tool_guard_blocked",
                        "tool": action,
                        "reason": guard_error,
                        "iteration": iteration,
                    }
                )
            else:
                observation, observation_full = await self._execute_tool(
                    tool_name=action,
                    tool_input=effective_action_input,
                    trace=trace,
                    context=context,
                )

            step.observation = observation
            step.observation_full = observation_full

            stream_events.append(
                {
                    "type": "observation",
                    "content": observation,
                    "content_full": observation_full,
                    "iteration": iteration,
                    "is_error": observation.startswith("ERROR:"),
                }
            )

            call_id = call.get("id", f"call_{action}")
            messages.append(
                {
                    "role": "tool",
                    "content": observation,
                    "tool_call_id": call_id,
                    "name": action,
                }
            )

        return {
            "messages": messages,
            "trace": trace,
            "tool_call_history": tool_call_history,
            "stream_events": stream_events,
        }

    def _finalize_node(self, state: ReActGraphState) -> ReActGraphState:
        """Build final answer event from the latest model response."""
        trace = state.get("trace") or AgentTrace()
        error = state.get("error")
        iteration = state.get("iteration", 0)
        stream_events: List[Dict[str, Any]] = []

        if error:
            trace.success = False
            trace.error = error
            trace.final_answer = trace.final_answer or f"Xin loi, da xay ra loi: {error}"
            stream_events.append({"type": "error", "message": error})
            return {
                "trace": trace,
                "final_answer": trace.final_answer,
                "stream_events": stream_events,
            }

        current_message = state.get("current_message", {}) or {}
        thought = current_message.get("content", "") or ""
        tool_calls = state.get("tool_calls", []) or []

        # Mirror legacy run() behavior: when no tool call, store one thought-only step.
        if not tool_calls and thought:
            should_add_step = (
                not trace.steps
                or trace.steps[-1].step_number != iteration
                or trace.steps[-1].action is not None
            )
            if should_add_step:
                trace.add_step(AgentStep(step_number=max(iteration, 1), thought=thought))

        final_answer = thought or trace.final_answer or "Khong co cau tra loi."
        trace.success = True
        trace.final_answer = final_answer

        stream_events.append(
            {
                "type": "answer",
                "content": final_answer,
                "created_tasks": trace.created_tasks,
                "iteration": iteration,
                "total_steps": trace.total_steps,
            }
        )

        return {
            "trace": trace,
            "final_answer": final_answer,
            "stream_events": stream_events,
        }

    def _max_iterations_node(self, state: ReActGraphState) -> ReActGraphState:
        """Graceful completion when the max iteration budget is reached."""
        trace = state.get("trace") or AgentTrace()
        iteration = state.get("iteration", self.MAX_ITERATIONS)

        if trace.steps and trace.steps[-1].observation:
            final_answer = (
                "Ket qua tam thoi (gioi han vong lap): "
                + trace.steps[-1].observation[:500]
                + "..."
            )
            trace.success = True
        else:
            final_answer = "Khong the hoan thanh trong gioi han vong lap."
            trace.success = False
            trace.error = "Reached maximum iterations"

        trace.final_answer = final_answer

        return {
            "trace": trace,
            "final_answer": final_answer,
            "stream_events": [
                {
                    "type": "answer",
                    "content": final_answer,
                    "created_tasks": trace.created_tasks,
                    "iteration": iteration,
                    "total_steps": trace.total_steps,
                }
            ],
        }

    async def run_stream(self, query: str, context: Dict[str, Any], model_preference: str = "fast"):
        """Streaming execution API used by SSE routers."""
        self._prepare_runtime_context(context)

        if self._graph is None:
            async for event in self._run_stream_legacy(query, context, model_preference):
                yield event
            return

        initial_state: ReActGraphState = {
            "query": query,
            "context": context,
            "model_preference": model_preference,
            "messages": self._build_initial_messages(query, context),
            "iteration": 0,
            "max_iterations": self.MAX_ITERATIONS,
            "trace": AgentTrace(),
            "tool_call_history": {},
            "tool_calls": [],
            "stream_events": [],
        }

        try:
            async for update in self._graph.astream(initial_state, stream_mode="updates"):
                if not isinstance(update, dict):
                    continue
                for node_payload in update.values():
                    if not isinstance(node_payload, dict):
                        continue
                    for event in node_payload.get("stream_events", []):
                        yield event
        except Exception as exc:
            logger.error("LangGraph run_stream error: %s", exc)
            yield {"type": "error", "message": str(exc)}

    async def run(
        self,
        query: str,
        context: Dict[str, Any],
        model_preference: str = "fast",
        shared_messages: Optional[List[Dict[str, Any]]] = None,
    ) -> AgentTrace:
        """Non-streaming execution API used by planning and classic chat paths."""
        self._prepare_runtime_context(context)

        if self._graph is None:
            return await self._run_legacy(query, context, model_preference, shared_messages)

        trace = AgentTrace()
        try:
            if shared_messages is not None:
                messages = list(shared_messages)
                messages.append({"role": "user", "content": f"[Continue task]\n{query}"})
            else:
                messages = self._build_initial_messages(query, context)

            initial_state: ReActGraphState = {
                "query": query,
                "context": context,
                "model_preference": model_preference,
                "messages": messages,
                "iteration": 0,
                "max_iterations": self.MAX_ITERATIONS,
                "trace": trace,
                "tool_call_history": {},
                "tool_calls": [],
                "stream_events": [],
            }

            final_state = await self._graph.ainvoke(initial_state)
            final_trace = final_state.get("trace", trace)

            if shared_messages is not None:
                shared_messages.clear()
                shared_messages.extend(final_state.get("messages", messages))

            if final_state.get("error") and not final_trace.error:
                final_trace.error = final_state["error"]
                if not final_trace.final_answer:
                    final_trace.final_answer = f"Xin loi, da xay ra loi: {final_state['error']}"

            if final_state.get("final_answer") and not final_trace.final_answer:
                final_trace.final_answer = final_state["final_answer"]

            return final_trace

        except Exception as exc:
            logger.error("LangGraph run error: %s", exc)
            trace.success = False
            trace.error = str(exc)
            trace.final_answer = f"Xin loi, da xay ra loi: {exc}"
            return trace

    async def _run_stream_legacy(self, query: str, context: Dict[str, Any], model_preference: str = "fast"):
        """Legacy loop retained only as a safe fallback when LangGraph is unavailable."""
        trace = AgentTrace()
        messages = self._build_initial_messages(query, context)
        tool_call_history: Dict[str, int] = {}

        try:
            for iteration in range(self.MAX_ITERATIONS):
                yield {"type": "iteration_start", "iteration": iteration + 1, "max_iterations": self.MAX_ITERATIONS}

                response_dict = await self.llm._make_request(
                    messages=messages,
                    temperature=0.7,
                    max_tokens=2500,
                    model_preference=model_preference,
                    tools=self.api_tools,
                    tool_choice="auto",
                )

                if isinstance(response_dict, dict):
                    message = response_dict
                else:
                    message = {"role": "assistant", "content": str(response_dict)}

                messages.append(message)
                thought = message.get("content", "")
                if thought:
                    yield {"type": "thought", "content": thought, "iteration": iteration + 1}

                tool_calls = message.get("tool_calls", [])
                if not tool_calls:
                    final_answer = thought or "Khong co cau tra loi."
                    trace.success = True
                    trace.final_answer = final_answer
                    yield {
                        "type": "answer",
                        "content": final_answer,
                        "created_tasks": trace.created_tasks,
                        "iteration": iteration + 1,
                        "total_steps": trace.total_steps,
                    }
                    return

                for call in tool_calls:
                    function_call = call.get("function", {})
                    action = function_call.get("name")
                    try:
                        action_input = json.loads(function_call.get("arguments", "{}"))
                    except Exception:
                        action_input = {}
                    effective_action_input = self._augment_tool_input_for_execution(action, action_input, context)

                    step = AgentStep(
                        step_number=iteration + 1,
                        thought=thought,
                        action=action,
                        action_input=effective_action_input,
                    )
                    trace.add_step(step)

                    yield {
                        "type": "action",
                        "tool": action,
                        "input": effective_action_input,
                        "iteration": iteration + 1,
                    }

                    guard_error = self._check_tool_call_guard(
                        action,
                        effective_action_input,
                        tool_call_history,
                        runtime_context=context,
                    )
                    if guard_error:
                        observation = f"ERROR: {guard_error}"
                        observation_full = observation
                        yield {
                            "type": "tool_guard_blocked",
                            "tool": action,
                            "reason": guard_error,
                            "iteration": iteration + 1,
                        }
                    else:
                        observation, observation_full = await self._execute_tool(
                            tool_name=action,
                            tool_input=effective_action_input,
                            trace=trace,
                            context=context,
                        )

                    step.observation = observation
                    step.observation_full = observation_full
                    yield {
                        "type": "observation",
                        "content": observation,
                        "content_full": observation_full,
                        "iteration": iteration + 1,
                        "is_error": observation.startswith("ERROR:"),
                    }

                    messages.append(
                        {
                            "role": "tool",
                            "content": observation,
                            "tool_call_id": call.get("id", f"call_{action}"),
                            "name": action,
                        }
                    )

            # If we get here, we hit max iterations.
            if trace.steps and trace.steps[-1].observation:
                fallback_answer = "Ket qua tam thoi (gioi han vong lap): " + trace.steps[-1].observation[:500] + "..."
                yield {
                    "type": "answer",
                    "content": fallback_answer,
                    "created_tasks": trace.created_tasks,
                    "iteration": self.MAX_ITERATIONS,
                    "total_steps": trace.total_steps,
                }
            else:
                yield {"type": "error", "message": "Reached maximum iterations"}

        except Exception as exc:
            logger.error("Legacy run_stream error: %s", exc)
            yield {"type": "error", "message": str(exc)}

    async def _run_legacy(
        self,
        query: str,
        context: Dict[str, Any],
        model_preference: str = "fast",
        shared_messages: Optional[List[Dict[str, Any]]] = None,
    ) -> AgentTrace:
        """Legacy non-streaming loop retained as fallback only."""
        trace = AgentTrace()

        if shared_messages is not None:
            messages = shared_messages
            messages.append({"role": "user", "content": f"[Continue task]\n{query}"})
        else:
            messages = self._build_initial_messages(query, context)

        tool_call_history: Dict[str, int] = {}

        try:
            for iteration in range(self.MAX_ITERATIONS):
                response_dict = await self.llm._make_request(
                    messages=messages,
                    temperature=0.7,
                    max_tokens=2500,
                    model_preference=model_preference,
                    tools=self.api_tools,
                    tool_choice="auto",
                )

                if isinstance(response_dict, dict):
                    message = response_dict
                else:
                    message = {"role": "assistant", "content": str(response_dict)}

                messages.append(message)
                thought = message.get("content", "")
                tool_calls = message.get("tool_calls", [])

                if not tool_calls:
                    trace.add_step(AgentStep(step_number=iteration + 1, thought=thought))
                    trace.success = True
                    trace.final_answer = thought or "Khong co cau tra loi."
                    return trace

                for call in tool_calls:
                    function_call = call.get("function", {})
                    action = function_call.get("name")
                    try:
                        action_input = json.loads(function_call.get("arguments", "{}"))
                    except Exception:
                        action_input = {}
                    effective_action_input = self._augment_tool_input_for_execution(action, action_input, context)

                    step = AgentStep(
                        step_number=iteration + 1,
                        thought=thought,
                        action=action,
                        action_input=effective_action_input,
                    )
                    trace.add_step(step)

                    guard_error = self._check_tool_call_guard(
                        action,
                        effective_action_input,
                        tool_call_history,
                        runtime_context=context,
                    )
                    if guard_error:
                        observation = f"ERROR: {guard_error}"
                        observation_full = observation
                    else:
                        observation, observation_full = await self._execute_tool(
                            tool_name=action,
                            tool_input=effective_action_input,
                            trace=trace,
                            context=context,
                        )
                    step.observation = observation
                    step.observation_full = observation_full

                    messages.append(
                        {
                            "role": "tool",
                            "content": observation,
                            "tool_call_id": call.get("id", f"call_{action}"),
                            "name": action,
                        }
                    )

            trace.error = "Reached maximum iterations"
            trace.success = False
            if trace.steps and trace.steps[-1].observation:
                trace.final_answer = "Ket qua tam thoi (gioi han vong lap): " + trace.steps[-1].observation[:500] + "..."
                trace.success = True

        except Exception as exc:
            logger.error("Legacy run error: %s", exc)
            trace.error = str(exc)
            trace.success = False
            trace.final_answer = f"Xin loi, da xay ra loi: {exc}"

        return trace

    def format_response_with_trace(self, trace: AgentTrace, include_trace: bool = False) -> str:
        response = trace.final_answer or "Khong the tra loi cau hoi."
        if include_trace and trace.steps:
            response += "\n\n---\n**Cac buoc da thuc hien:**\n"
            for step in trace.steps:
                if step.action:
                    response += f"\n- Goi: {step.action}"
        return response


react_agent = ReActAgent()
