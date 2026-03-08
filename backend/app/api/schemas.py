from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class TaskCreate(BaseModel):
    title: str
    priority: Optional[int] = 2
    label: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    priority: Optional[int] = None
    label: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    status: Optional[str] = None

class TaskResponse(TaskCreate):
    id: int
    status: str
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

    class Config:
        from_attributes = True

class ChatRequest(BaseModel):
    message: str
    timestamp: Optional[datetime] = None

class TaskBriefInfo(BaseModel):
    title: str = Field(description="Tên ngắn gọn của đầu việc (ví dụ: Học bài, Tập gym)"),
    type: Optional[str] = Field(description="Hành động thực hiện", default=None) # create, update, delete
    requirement: str = Field(description="Toàn bộ yêu cầu về thời gian, tần suất, thời lượng (ví dụ: 5 buổi/tuần, mỗi buổi 3 tiếng)")

class UserRule(BaseModel):
    rule: str = Field(description="Một quy tắc hoặc ưu tiên mà người dùng muốn AI tuân theo khi xếp lịch (ví dụ: Cố gắng xếp lịch cân bằng, nghỉ giữa các task 15 phút)")

class TaskBriefList(BaseModel):
    tasks: List[TaskBriefInfo]
    rules: Optional[UserRule]

class ScheduledTask(BaseModel):
    title: str
    start_time: str # Format: YYYY-MM-DD HH:MM:SS
    duration_minutes: int
    include_in_brief: str # Lưu lại yêu cầu thô sinh ra task này

# Cập nhật Request xếp lịch: Nhận danh sách brief thay vì đọc DB
class ScheduleRequest(BaseModel):
    briefs: List[TaskBriefInfo]
    user_rules: Optional[str] = None