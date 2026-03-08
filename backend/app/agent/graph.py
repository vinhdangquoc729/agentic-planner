# backend/app/agent/graph.py

from sched import Event
from typing import List, Optional, TypedDict
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, BaseMessage, ToolMessage
from app.agent.prompts import SCHEDULER_SYSTEM_PROMPT
from app.agent.utils import parse_json, write_to_log as log
from app.agent.tools import add_multiple_tasks_to_db, delete_multiple_tasks_from_db, get_schedule_in_range, add_task_to_db, check_schedule_overlaps, delete_task_from_db, move_task_time
from app.models.task import Task
import json

# backend/app/agent/graph.py
from typing import List, TypedDict, Annotated
import operator
from app.api.schemas import TaskBriefInfo

class AgentState(TypedDict):
    remaining_briefs: List[TaskBriefInfo]
    current_schedule: List[dict]
    user_rules: str
    decisions: Annotated[List[dict], operator.add]
    feedback: Optional[str]
    is_finished: bool
    last_response: Optional[object]
    messages: Annotated[List[BaseMessage], operator.add]


tools = [get_schedule_in_range, add_task_to_db, add_multiple_tasks_to_db, delete_task_from_db, delete_multiple_tasks_from_db, move_task_time, check_schedule_overlaps]

# Create a mapping of tool names to actual tool objects
tools_map = {tool.name: tool for tool in tools}

async def tool_execution_node(state: AgentState):
    """Execute tools called by the LLM and add results to messages"""
    last_response = state.get("last_response")
    log(f"Tool execution node received last_response with {len(last_response.tool_calls) if last_response and hasattr(last_response, 'tool_calls') else 0} tool calls")

    if not last_response or not hasattr(last_response, "tool_calls") or not last_response.tool_calls:
        log("No tool calls found, returning empty")
        return {}

    # Execute each tool call
    tool_results = []
    for i, tool_call in enumerate(last_response.tool_calls):
        log(f"\n=== Tool Call {i+1} ===")
        log(f"Tool call type: {type(tool_call)}")
        log(f"Tool call repr: {repr(tool_call)}")
        log(f"Tool call dir: {[attr for attr in dir(tool_call) if not attr.startswith('_')]}")

        # tool_call can be a ToolCall object or a dict, handle both
        if isinstance(tool_call, dict):
            tool_name = tool_call.get("name")
            tool_args = tool_call.get("args")
            tool_id = tool_call.get("id")
            tool_input = tool_args  # args is already a dict, not a string
            log(f"Handling as dict: name={tool_name}, args={tool_input}")
        else:
            # It's a ToolCall object - try different attribute names
            tool_name = getattr(tool_call, 'name', None)
            tool_id = getattr(tool_call, 'id', None)

            # Try to get args - could be in different places
            tool_input = None
            if hasattr(tool_call, 'args'):
                tool_input = tool_call.args
                log(f"Found args via .args: {tool_input}")
            elif hasattr(tool_call, 'tool_input'):
                tool_input = tool_call.tool_input
                log(f"Found args via .tool_input: {tool_input}")
            elif hasattr(tool_call, 'input'):
                tool_input = tool_call.input
                log(f"Found args via .input: {tool_input}")
            else:
                log(f"WARNING: Could not find tool input in ToolCall object!", level="WARNING")
                tool_input = {}

        log(f"Executing tool: {tool_name} with args: {tool_input}")

        if tool_name not in tools_map:
            result = f"Tool {tool_name} not found"
            log(f"Tool {tool_name} not found!", level="ERROR")
        else:
            try:
                tool = tools_map[tool_name]
                # Call the tool with the arguments
                if tool_input is None:
                    result = f"Error: No arguments provided to tool {tool_name}"
                    log(f"Error: No arguments for {tool_name}", level="ERROR")
                else:
                    result = tool.invoke(tool_input)
                    log(f"Tool {tool_name} result: {result}")
            except Exception as e:
                result = f"Error executing tool: {str(e)}"
                log(f"Error executing tool {tool_name}: {str(e)}", level="ERROR")

        # Create a ToolMessage with the result
        tool_message = ToolMessage(
            content=str(result),
            tool_call_id=tool_id,
            name=tool_name
        )
        tool_results.append(tool_message)

    # Return the tool messages to be added to the state
    log(f"\nReturning {len(tool_results)} tool results")
    return {"messages": tool_results}

async def scheduler_node(state: AgentState):
    if not state.get("remaining_briefs"):
        return {"is_finished": True}

    from datetime import datetime
    current_time = datetime.now().strftime("%A, %Y-%m-%d %H:%M:%S")

    llm = ChatOpenAI(model="gpt-4o", temperature=0.1)
    llm_with_tools = llm.bind_tools(tools)
    current_brief = state["remaining_briefs"][0]
    prompt = [SystemMessage(content=SCHEDULER_SYSTEM_PROMPT)]
    new_messages_for_state = []

    # 1. Nếu đây là lần đầu (chưa có tin nhắn), tạo tin nhắn khởi đầu
    if not state.get("messages"):
        input_context = f"""
Current Time: {current_time}
User Rules: {state['user_rules']}
Target: {current_brief.title} - {current_brief.requirement}. Type: {current_brief.type}
        """
        initial_human_message = HumanMessage(content=input_context)
        prompt.append(initial_human_message)
        new_messages_for_state.append(initial_human_message)
        log(f"First call - scheduler_node created initial prompt")
    else:
        # 2. Nếu đang trong luồng (đã có Tool kết quả), chỉ cần gửi tiếp lịch sử
        prompt.extend(state["messages"])  # Include all previous messages for context
        context_reminder = f"Current Time: {current_time}. User Rules: {state['user_rules']}. Continuing to schedule task: {current_brief.title} - {current_brief.requirement}. Type: {current_brief.type}"
        prompt.append(HumanMessage(content=context_reminder))
        new_messages_for_state.append(HumanMessage(content=context_reminder))
        log(f"Follow-up call - using message history with {len(state['messages'])} previous messages")

    # 3. Nếu có feedback từ validator, thêm nó như một lời nhắc mới nhất
    if state.get("feedback"):
        feedback = HumanMessage(content=f"Validator feedback: {state['feedback']}\n\nPlease continue scheduling task: {current_brief.title} - {current_brief.requirement}. Type: {current_brief.type}")
        prompt.append(feedback)
        new_messages_for_state.append(feedback)
        log(f"Added feedback: {state['feedback']}")

    log(f"Invoking LLM with prompt: {[msg.content for msg in prompt]}")
    response = await llm_with_tools.ainvoke(prompt)
    log(f"Scheduler node received response with {'tool_calls' if hasattr(response, 'tool_calls') and response.tool_calls else 'no tool_calls'}")
    new_messages_for_state.append(response)
    # Always return the response, regardless of first call or follow-up
    return {
        "messages": new_messages_for_state,
        "last_response": response,
        "feedback": None
    }

def router(state: AgentState):
    """Route based on whether the LLM called tools"""
    has_tools = state.get("last_response") and hasattr(state["last_response"], "tool_calls") and state["last_response"].tool_calls
    if has_tools:
        log(f"Router: Routing to TOOLS (LLM made tool calls)")
        return "tools"
    log(f"Router: Routing to VALIDATOR (No tool calls)")
    return "validator"

def validator_node(state: AgentState):
    """Xác thực và chuyển sang brief tiếp theo nếu không có xung đột"""
    # 1. Kiểm tra chồng chéo thực tế trong DB
    log(f"Validator node: Checking for overlaps...")
    overlaps = check_schedule_overlaps.invoke({})
    log(f"Validator node: Overlaps result: {overlaps}")

    if overlaps and "conflict" in str(overlaps):
        # Nếu có xung đột, KHÔNG xóa brief, yêu cầu AI sửa lại
        feedback_msg = f"Conflict detected: {overlaps}. Please resolve using move_task_time or delete_task_from_db tools."
        log(f"Validator node: Conflict detected, sending feedback to retry", level="WARNING")
        return {
            "is_finished": False,
            "feedback": feedback_msg
        }

    # 2. Nếu không có xung đột, ta coi brief này đã được xếp xong thành công
    # Xóa brief hiện tại ra khỏi danh sách chờ
    current_briefs = state.get("remaining_briefs", [])
    log(f"Validator node: No conflicts. Current briefs count: {len(current_briefs)}")

    if not current_briefs:
        log(f"Validator node: No more briefs, finishing")
        return {"is_finished": True}

    # Xóa brief đã xong
    new_briefs = current_briefs[1:]
    log(f"Validator node: Brief completed, moving to next. Remaining: {len(new_briefs)}")

    return_dict = {
        "remaining_briefs": new_briefs,
        "is_finished": len(new_briefs) == 0,
        "feedback": "Brief completed successfully. Moving to next task." if len(new_briefs) > 0 else "All briefs completed!",
        "messages": []  # Clear messages for fresh start on next brief
    }
    return return_dict

def should_continue(state: AgentState):
    if state["is_finished"]:
        log(f"Should continue: False (is_finished=True), ending workflow")
        return "end"
    log(f"Should continue: True, looping back to planner")
    return "continue"

workflow = StateGraph(AgentState)

workflow.add_node("planner", scheduler_node)
workflow.add_node("tools", tool_execution_node)
workflow.add_node("validator", validator_node)

workflow.set_entry_point("planner")

workflow.add_conditional_edges("planner", router, {
    "tools": "tools",
    "validator": "validator"
})

workflow.add_edge("tools", "planner")
# Validator -> back to Planner or End
workflow.add_conditional_edges(
    "validator",
    should_continue,
    {
        "continue": "planner",
        "end": END
    }
)

app_agent = workflow.compile()