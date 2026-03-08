import json
import re
import os
from datetime import datetime

def parse_json(content: str):
    match = re.search(r'\{.*\}', content, re.DOTALL)
    if match:
        return json.loads(match.group())
    raise ValueError("AI không trả về đúng định dạng JSON")

def update_local_context(pending_tasks, current_events, decision):
    """Cập nhật trạng thái tạm thời để AI biết slot đã bị chiếm"""
    task_id = decision.get('task_id')
    task_done = decision.get('task_done', True) # Mặc định là xong nếu AI không nói gì
    
    for i, task in enumerate(pending_tasks):
        if task['id'] == task_id:
            # 1. Luôn thêm vào lịch hiện tại để AI không xếp đè lên ở vòng lặp sau
            current_events.append({
                "title": task.get('title', 'Busy'),
                "start": decision['start_time'],
                "end": decision['end_time']
            })
            
            # 2. Chỉ xóa khỏi danh sách chờ khi AI xác nhận đã xếp xong toàn bộ số buổi
            if task_done:
                pending_tasks.pop(i)
            break


def write_to_log(message: str, log_file: str = "logs/app.log", level: str = "INFO"):
    """
    Write a message to a log file with timestamp and log level.
    
    Args:
        message: The message to log
        log_file: Path to the log file (default: logs/app.log)
        level: Log level (INFO, WARNING, ERROR, DEBUG)
    """
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    
    # Format timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Format log message
    formatted_message = f"[{timestamp}] [{level}] {message}\n"
    
    # Append to log file
    try:
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(formatted_message)
    except IOError as e:
        print(f"Error writing to log file {log_file}: {e}")