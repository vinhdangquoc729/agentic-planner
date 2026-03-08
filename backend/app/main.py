from datetime import datetime
from app.agent.scheduler import run_agentic_scheduler
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.db import get_db, engine, Base
from app.models.task import Task
from app.api.schemas import ScheduleRequest, ChatRequest, TaskResponse, TaskCreate, TaskUpdate
from app.agent.parser import parse_multi_tasks
from app.models.task import Task
from fastapi.middleware.cors import CORSMiddleware

# Tự động tạo bảng nếu chưa có (Backup cho init.sql)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Agentic Planner API")
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

# Cấu hình CORS để Frontend (Next.js) có thể gọi API
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins, # Trong thực tế nên giới hạn lại
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/tasks", response_model=List[TaskResponse])
def read_tasks(db: Session = Depends(get_db)):
    return db.query(Task).all()

@app.patch("/tasks/confirm-all", response_model=dict)
def confirm_all_tasks(db: Session = Depends(get_db)):
    updated_count = db.query(Task).filter(Task.status == 'proposed').update({'status': 'confirmed'})
    db.commit()
    return {
        "status": "success",
        "message": f"Confirmed {updated_count} proposed tasks",
        "confirmed_count": updated_count
    }

@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task_update: TaskUpdate, db: Session = Depends(get_db)):
    db_task = db.query(Task).filter(Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Update only the fields that are provided
    update_data = task_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(db_task, field, value)

    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task

@app.delete("/tasks/{task_id}", response_model=dict)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    db_task = db.query(Task).filter(Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")

    db.delete(db_task)
    db.commit()
    return {"status": "success", "message": "Task deleted successfully", "deleted_id": task_id}

@app.post("/tasks", response_model=TaskResponse)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    db_task = Task(**task.model_dump(), status='confirmed')
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task

@app.get("/")
def health_check():
    return {"status": "ok", "message": "Agentic Backend is running"}

# @app.post("/chat")
# async def chat_with_agent(request: ChatRequest, db: Session = Depends(get_db)):
#     try:
#         # AI bóc tách toàn bộ các task từ đoạn văn dài
#         extracted_data = parse_multi_tasks(request.message)
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

#     if not extracted_data.tasks:
#         return {"reply": "Tôi không tìm thấy công việc nào trong yêu cầu của bạn."}

#     created_tasks = []
#     for t in extracted_data.tasks:
#         new_task = Task(
#             title=t.title,
#             priority=t.priority,
#             duration_minutes=t.duration_minutes,
#             time_preference=t.time_preference,
#             is_fixed=t.is_fixed,
#             # Nếu có giờ bắt đầu cụ thể từ AI, lưu vào luôn
#             start_time=datetime.fromisoformat(t.start_time) if t.start_time else None,
#             status="pending"
#         )
#         db.add(new_task)
#         created_tasks.append(new_task)
    
#     db.commit()

#     return {
#         "reply": f"Tôi đã ghi nhận {len(created_tasks)} công việc mới. Bạn có muốn tôi bắt đầu xếp chúng vào lịch tháng không?",
#         "tasks": [t.title for t in created_tasks]
#     }

@app.post("/chat")
async def chat_with_agent(request: ChatRequest):
    try:
        # AI chỉ bóc tách cấu trúc, không lưu DB
        extracted_data = parse_multi_tasks(request.message)
        requirement_lines = []

        if not extracted_data.tasks:
            return {"reply": "Tôi không tìm thấy công việc nào."}

        # Trả về danh sách để Frontend hiển thị cho người dùng xác nhận\
        task_lines = [
            f"+ Task {i+1}: {task.title} - {task.requirement}" 
            for i, task in enumerate(extracted_data.tasks)
        ]
        if extracted_data.rules and extracted_data.rules.rule:
            requirement_lines = [f"  - {extracted_data.rules.rule}"]

        # 2. Nối các dòng lại bằng dấu xuống dòng \n
        task_list_str = "\n".join(task_lines)
        requirement_list_str = "\n".join(requirement_lines) if requirement_lines else "Không có yêu cầu chi tiết nào được trích xuất."

        # 3. Ráp vào thông điệp cuối cùng
        reply_message = (
            f"Tôi đã ghi nhận {len(extracted_data.tasks)} yêu cầu sau:\n"
            f"{task_list_str}\n"
            f"Yêu cầu chi tiết:\n{requirement_list_str}\n"
            f"Bạn có muốn tôi bắt đầu xếp lịch không?"
        )
        return {
            "reply": reply_message,
            "parsed_tasks": extracted_data.tasks 
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate-schedule")
async def generate_schedule(request: ScheduleRequest, db: Session = Depends(get_db)):
    # Chỉ lấy các sự kiện đã có để làm ngữ cảnh (tránh xếp chồng)
    existing_events_db = db.query(Task).filter(
        Task.status.in_(["confirmed", "proposed"]),
        Task.start_time != None
    ).all()

    existing_list = [
        {
            "title": t.title,
            "start": t.start_time.strftime("%Y-%m-%d %H:%M:%S"),
            "end": t.end_time.strftime("%Y-%m-%d %H:%M:%S")
        } for t in existing_events_db
    ]

    try:
        # Truyền trực tiếp request.briefs vào scheduler
        result = await run_agentic_scheduler(
            db=db,
            briefs=request.briefs,
            current_events=existing_list,
            user_rules=request.user_rules
        )
        return {
            "status": "success",
            "message": "Agent đã hoàn thành việc xếp lịch trực tiếp vào Database.",
            "details": result
        }
    except Exception as e:
        print(f"DEBUG: Lỗi Agent tại /generate-schedule: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống Agent: {str(e)}")