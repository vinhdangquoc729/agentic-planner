# backend/app/agent/tool.py

from langchain_core.tools import tool
from app.core.db import SessionLocal
from app.models.task import Task
from datetime import datetime
from typing import List, Dict

@tool
def get_schedule_in_range(start_time_str: str, end_time_str: str) -> List[Dict]:
    """
    Get a list of tasks scheduled within a specific time range.
    Use this tool to check for available slots or view existing schedules to avoid conflicts.
    
    Args:
        start_time_str (str): Start time for the search (Format: 'YYYY-MM-DD HH:MM:SS')
        end_time_str (str): End time for the search (Format: 'YYYY-MM-DD HH:MM:SS')
    
    Returns:
        List[Dict]: List of tasks within the specified time range.
    """
    db = SessionLocal()
    try:
        print(f"Querying schedule from {start_time_str} to {end_time_str}...")
        start_dt = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
        end_dt = datetime.strptime(end_time_str, "%Y-%m-%d %H:%M:%S")
        
        tasks = db.query(Task).filter(
            Task.start_time >= start_dt,
            Task.start_time <= end_dt,
            Task.status.in_(['proposed', 'confirmed'])
        ).all()
        
        return [
            {
                "id": t.id,
                "title": t.title,
                "start": t.start_time.strftime("%Y-%m-%d %H:%M:%S") if t.start_time else None,
                "end": t.end_time.strftime("%Y-%m-%d %H:%M:%S") if t.end_time else None,
                "status": t.status,
                "requirement": t.label
            } for t in tasks
        ]
    except Exception as e:
        return [{"error": f"Error when querying schedule: {str(e)}"}]
    finally:
        db.close()

def get_all_schedule() -> List[Dict]:
    """
    Get a list of all tasks in the schedule, regardless of time.
    Use this tool when you want to review the entire schedule or check for any existing tasks before making decisions.
    
    Returns:
        List[Dict]: List of all tasks in the schedule.
    """
    db = SessionLocal()
    try:
        print("Querying all scheduled tasks...")
        tasks = db.query(Task).filter(
            Task.status.in_(['proposed', 'confirmed'])
        ).all()
        
        return [
            {
                "id": t.id,
                "title": t.title,
                "start": t.start_time.strftime("%Y-%m-%d %H:%M:%S") if t.start_time else None,
                "end": t.end_time.strftime("%Y-%m-%d %H:%M:%S") if t.end_time else None,
                "status": t.status,
                "label": t.label
            } for t in tasks
        ]
    except Exception as e:
        return [{"error": f"Error when querying all schedule: {str(e)}"}]
    finally:
        db.close()

@tool
def add_task_to_db(
    title: str, 
    start_time_str: str, 
    end_time_str: str, 
    duration_minutes: int, 
    requirement_label: str
) -> str:
    """
    Add a new work session to the database that has been scheduled.
    Use this tool immediately after you decide on the time for a task.
    
    Args:
        title (str): Title of the work/study session.
        start_time_str (str): Start time (Format: 'YYYY-MM-DD HH:MM:SS').
        end_time_str (str): End time (Format: 'YYYY-MM-DD HH:MM:SS').
        duration_minutes (int): Duration of the session in minutes.
        requirement_label (str): Initial raw requirement (include_in_brief) to retrieve the source.
    
    Returns:
        str: Message indicating success or error result.
    """
    db = SessionLocal() # Khởi tạo session để tương tác với MySQL
    try:
        print(f"Adding task to DB: {title} from {start_time_str} to {end_time_str} with duration {duration_minutes} minutes.")
        start_dt = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
        end_dt = datetime.strptime(end_time_str, "%Y-%m-%d %H:%M:%S")
        
        new_task = Task(
            title=title,
            start_time=start_dt,
            end_time=end_dt,
            duration_minutes=duration_minutes,
            label=requirement_label[:5000],
            status='proposed',
            is_fixed=False
        )
        
        db.add(new_task)
        db.commit()
        return f"Success: Added task '{title}' scheduled at {start_time_str}."
    except Exception as e:
        db.rollback()
        return f"Error: Could not add task to DB. Details: {str(e)}"
    finally:
        db.close()

@tool
def add_multiple_tasks_to_db(
    title: str,
    sessions: List[dict],
    requirement_label: str
) -> str:
    """
    Add multiple work/study sessions to the database in a single call.
    Use this tool when you have identified multiple available time slots for the same requirement.
    
    Args:
        title (str): Title of the work/study session.
        sessions (List[dict]): List of sessions, each containing:
            - "start_time": str (Format: 'YYYY-MM-DD HH:MM:SS')
            - "end_time": str (Format: 'YYYY-MM-DD HH:MM:SS')
            - "duration_minutes": int
        requirement_label (str): Initial raw requirement label.
    
    Returns:
        str: Message indicating the result of batch saving.
    """
    db = SessionLocal()
    added_count = 0
    try:
        for session in sessions:
            start_dt = datetime.strptime(session["start_time"], "%Y-%m-%d %H:%M:%S")
            end_dt = datetime.strptime(session["end_time"], "%Y-%m-%d %H:%M:%S")
            
            new_task = Task(
                title=title,
                start_time=start_dt,
                end_time=end_dt,
                duration_minutes=session["duration_minutes"],
                label=requirement_label[:5000],
                status='proposed',
                is_fixed=False
            )
            
            db.add(new_task)
            added_count += 1

        db.commit()
        return f"Success: Added {added_count} sessions for task '{title}' to the database."
    except Exception as e:
        db.rollback()
        return f"Error: Could not batch add tasks. Details: {str(e)}"
    finally:
        db.close()

@tool
def delete_task_from_db(task_id: int) -> str:
    """
    Delete a task record from the database based on its ID.
    Use this tool when the user wants to cancel a schedule or when you need
    to delete old sessions to reorganize a new, more optimized schedule.
    
    Args:
        task_id (int): The ID of the task to be deleted from the database.
    
    Returns:
        str: A message indicating successful deletion or an error message if the ID is not found.
    """
    db = SessionLocal() 
    try:
        print(f"Attempting to delete task with ID: {task_id} from DB...")
        task_to_delete = db.query(Task).filter(Task.id == task_id).first()
        
        if not task_to_delete:
            return f"Error: No task found with ID {task_id} to delete."
        
        title = task_to_delete.title # Lưu lại tên để thông báo
        db.delete(task_to_delete)
        db.commit() # Xác nhận thay đổi
        return f"Success: Deleted task '{title}' (ID: {task_id}) from schedule."
    except Exception as e:
        db.rollback() # Hoàn tác nếu lỗi
        return f"Error: Could not delete task. Details: {str(e)}"
    finally:
        db.close() 

@tool
def delete_multiple_tasks_from_db(task_ids: List[int]) -> str:
    """
    Delete multiple Task records from the database based on a list of IDs.
    Use this tool when you need to cancel an entire old schedule or
    clean up multiple sessions to optimize and reorganize a new schedule.
    
    Args:
        task_ids (List[int]): List of task IDs to be deleted.
    
    Returns:
        str: Summary message indicating the number of tasks successfully deleted or any errors that occurred.
    """
    db = SessionLocal()
    try:
        print(f"Attempting to delete tasks with IDs: {task_ids} from DB...")
        
        # 1. Tìm các task thực sự tồn tại trong danh sách ID gửi lên
        existing_tasks = db.query(Task).filter(Task.id.in_(task_ids)).all()
        found_ids = [t.id for t in existing_tasks]
        
        if not found_ids:
            return f"Error: No tasks found for the provided IDs: {task_ids}."

        # 2. Thực hiện xóa hàng loạt (Sử dụng synchronize_session=False để tối ưu tốc độ)
        db.query(Task).filter(Task.id.in_(found_ids)).delete(synchronize_session=False)
        db.commit()
        
        # 3. Tính toán xem có ID nào bị thiếu không để báo lại cho Agent
        missing_ids = list(set(task_ids) - set(found_ids))
        result_msg = f"Success: Deleted {len(found_ids)} tasks from database."
        
        if missing_ids:
            result_msg += f" (Note: IDs {missing_ids} were not found and skipped)."
            
        return result_msg

    except Exception as e:
        db.rollback()
        return f"Error: Could not delete tasks. Details: {str(e)}"
    finally:
        db.close()

@tool
def move_task_time(task_id: int, new_start_time_str: str, new_end_time_str: str) -> str:
    """
    Move the start and end time of an existing task in the database to a new time slot.
    Use this tool when you need to resolve scheduling conflicts or when the user wants to change work hours.
    
    Args:
        task_id (int): The ID of the task to be rescheduled.
        new_start_time_str (str): New start time (Format: 'YYYY-MM-DD HH:MM:SS').
        new_end_time_str (str): New end time (Format: 'YYYY-MM-DD HH:MM:SS').
    
    Returns:
        str: A message indicating successful update or an error if the task ID is not found.
    """
    db = SessionLocal()
    try:
        print(f"Attempting to move task with ID: {task_id} to new time slot {new_start_time_str} - {new_end_time_str}...")
        task = db.query(Task).filter(Task.id == task_id).first()
        
        if not task:
            return f"Error: No task found with ID {task_id} to update."
        
        start_dt = datetime.strptime(new_start_time_str, "%Y-%m-%d %H:%M:%S")
        end_dt = datetime.strptime(new_end_time_str, "%Y-%m-%d %H:%M:%S")
        
        task.start_time = start_dt
        task.end_time = end_dt
        
        duration = (end_dt - start_dt).total_seconds() / 60
        task.duration_minutes = int(duration)
        
        db.commit() # Lưu thay đổi vào MySQL
        return f"Success: Moved task '{task.title}' to new time slot {new_start_time_str} - {new_end_time_str}."
    
    except Exception as e:
        db.rollback()
        return f"Error: Could not move task time. Details: {str(e)}"
    finally:
        db.close() 

@tool
def check_schedule_overlaps() -> List[Dict]:
    """
    Check the entire schedule in the database to see if any tasks have overlapping time slots.
    Two tasks are considered overlapping if their time intervals intersect.
    This tool returns a list of conflicting task pairs so the validator can request the Agent to fix them.
    """
    db = SessionLocal()
    try:
        print("Checking for schedule overlaps in the database...")
        tasks = db.query(Task).filter(
            Task.status.in_(['proposed', 'confirmed']),
            Task.start_time.isnot(None),
            Task.end_time.isnot(None)
        ).order_by(Task.start_time).all()

        overlaps = []
        n = len(tasks)

        for i in range(n):
            for j in range(i + 1, n):
                t1 = tasks[i]
                t2 = tasks[j]

                if t1.start_time < t2.end_time and t2.start_time < t1.end_time:
                    overlaps.append({
                        "conflict": f"Conflict between Task ID {t1.id} ('{t1.title}') and Task ID {t2.id} ('{t2.title}')",
                        "task1": {
                            "id": t1.id,
                            "title": t1.title,
                            "start": t1.start_time.strftime("%Y-%m-%d %H:%M:%S"),
                            "end": t1.end_time.strftime("%Y-%m-%d %H:%M:%S")
                        },
                        "task2": {
                            "id": t2.id,
                            "title": t2.title,
                            "start": t2.start_time.strftime("%Y-%m-%d %H:%M:%S"),
                            "end": t2.end_time.strftime("%Y-%m-%d %H:%M:%S")
                        }
                    })
        
        return overlaps if overlaps else [{"message": "No overlapping schedule found."}]
    
    except Exception as e:
        return [{"error": f"Error checking overlaps: {str(e)}"}]
    finally:
        db.close()