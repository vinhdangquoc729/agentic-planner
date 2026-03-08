# backend/app/agent/scheduler.py
from datetime import datetime, timedelta
from requests import Session
from app.agent.prompts import SCHEDULER_SYSTEM_PROMPT
from app.models.task import Task
from .utils import parse_json, update_local_context
from langchain_openai import ChatOpenAI
from app.agent.parser import TaskBriefInfo, TaskBriefList
from typing import List, Optional
from app.agent.graph import app_agent
# def save_proposed_slot(db: Session, decision: dict):
#     """Cập nhật kết quả xếp lịch vào MySQL"""
#     task_id = decision.get("task_id")
#     task = db.query(Task).filter(Task.id == task_id).first()
    
#     if task:
#         try:
#             # Ép kiểu từ string sang datetime object
#             task.start_time = datetime.strptime(decision["start_time"], "%Y-%m-%d %H:%M:%S")
#             task.end_time = datetime.strptime(decision["end_time"], "%Y-%m-%d %H:%M:%S")
#             task.status = "proposed"
#             db.commit()
#             return True
#         except Exception as e:
#             print(f"Lỗi format thời gian: {e}")
#             db.rollback()
#     return False

# def save_proposed_slot(db: Session, decision: dict):
#     """Tạo một bản ghi Task mới cho session vừa được xếp lịch"""
#     # Lấy thông tin task gốc để copy
#     original_task = db.query(Task).filter(Task.id == decision["task_id"]).first()
    
#     if original_task:
#         try:
#             # Tạo một bản ghi mới đại diện cho 1 buổi đã xếp lịch
#             new_session = Task(
#                 title=original_task.title,
#                 requirement=original_task.requirement,
#                 start_time=datetime.strptime(decision["start_time"], "%Y-%m-%d %H:%M:%S"),
#                 end_time=datetime.strptime(decision["end_time"], "%Y-%m-%d %H:%M:%S"),
#                 status="proposed",
#                 is_fixed=False
#             )
#             db.add(new_session)
            
#             # Nếu AI báo đã xong toàn bộ, có thể cập nhật status task gốc thành 'scheduled'
#             if decision.get("task_done"):
#                 original_task.status = "scheduled"
                
#             db.commit()
#             return True
#         except Exception as e:
#             print(f"Lỗi: {e}")
#             db.rollback()
#     return False

# async def run_agentic_scheduler(db: Session, briefs: List[TaskBriefInfo], current_events, user_rules):
#     llm = ChatOpenAI(model="gpt-4o", temperature=0)
#     now = datetime.now().strftime("%A, %Y-%m-%d %H:%M:%S")
#     all_decisions = []

#     print(f"Running scheduler with {len(briefs)} briefs and {len(current_events)} existing events.")
#     for brief in briefs:
#         print(f"Scheduling for brief: {brief.title} with requirement: {brief.requirement}")
#         brief_done = False
#         while not brief_done:
#             input_context = f"""
#             Target Task Brief: {{ "title": "{brief.title}", "requirement": "{brief.requirement}" }}
#             Current Schedule Context: {current_events}
#             User Rules: {user_rules}
#             Current Time: {now}
#             """
#             print(f"Input context for LLM:\n{input_context}")
            
#             response = await llm.ainvoke([
#                 ("system", SCHEDULER_SYSTEM_PROMPT),
#                 ("user", input_context)
#             ])
            
#             decision = parse_json(response.content)
            
#             # Tính toán thời gian kết thúc
#             start_dt = datetime.strptime(decision["start_time"], "%Y-%m-%d %H:%M:%S")
#             end_dt = start_dt + timedelta(minutes=decision.get('duration_minutes', 30))
            
#             # Lưu buổi vừa xếp vào DB
#             new_task = Task(
#                 title=decision['title'],
#                 start_time=start_dt,
#                 end_time=end_dt,
#                 duration_minutes=decision.get('duration_minutes', 30),
#                 label=decision['include_in_brief'][:50], # Cắt ngắn để khớp với độ dài DB (String(50))
#                 status="proposed"
#             )
#             db.add(new_task)
#             db.commit()
            
#             # Cập nhật context cho vòng lặp tiếp theo
#             current_events.append({
#                 "title": decision['title'],
#                 "start": decision['start_time'],
#                 "end": end_dt.strftime("%Y-%m-%d %H:%M:%S")
#             })
            
#             all_decisions.append(decision)
#             brief_done = decision.get('brief_done', True)

#     return {"status": "success", "scheduled_count": len(all_decisions)}

async def run_agentic_scheduler(db: Session, briefs: List[TaskBriefInfo], current_events, user_rules):
    initial_state = {
        "remaining_briefs": briefs,
        "current_schedule": current_events,
        "user_rules": user_rules,
        "decisions": [],
        "is_finished": False,
        "feedback": None,
        "last_response": None,
        "messages": []
    }

    try:
        # Agent chạy và tự gọi add_task_to_db bên trong các node
        final_state = await app_agent.ainvoke(initial_state)

        # Trả về báo cáo, không cần loop để save DB ở đây nữa
        return {
            "status": "success",
            "summary": f"Đã xử lý xong {len(briefs)} yêu cầu thô.",
            "steps_taken": len(final_state["decisions"]),
            "decisions": final_state["decisions"]
        }
    except Exception as e:
        print(f"Error in run_agentic_scheduler: {str(e)}")
        import traceback
        traceback.print_exc()
        raise  # Re-raise the exception so the API handler can catch it