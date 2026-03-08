import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from typing import List, Optional
from dotenv import load_dotenv
from app.api.schemas import TaskBriefInfo, TaskBriefList
from app.agent.prompts import PARSER_SYSTEM_PROMPT

load_dotenv()

# class TaskInfo(BaseModel):
#     title: str = Field(description="Tên công việc")
#     priority: int = Field(description="Độ ưu tiên 1-3", default=2)
#     duration_minutes: int = Field(description="Thời lượng (phút)")
#     time_preference: Optional[str] = Field(description="morning, afternoon, evening hoặc cụ thể thứ trong tuần")
#     is_fixed: bool = Field(description="Nếu là lịch cố định (có giờ cụ thể) thì là True", default=False)
#     start_time: Optional[str] = Field(description="Giờ bắt đầu nếu là lịch cố định (ISO format)", default=None)

# # Đây là Class bao ngoài để AI trả về một danh sách
# class TaskList(BaseModel):
#     tasks: List[TaskInfo]

# def parse_multi_tasks(user_input: str):
#     llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
#     structured_llm = llm.with_structured_output(TaskList)
    
#     prompt = ChatPromptTemplate.from_messages([
#         ("system", """Bạn là trợ lý lập kế hoạch thông minh. 
#         Nhiệm vụ: Phân tách đoạn văn của người dùng thành danh sách các công việc cụ thể.
#         Lưu ý: 
#         1. Nếu người dùng nói 'tập gym 3 buổi 2-4-6', hãy tách thành 3 task riêng biệt.
#         2. Nếu là lịch cố định (fixed), hãy trích xuất đúng start_time.
#         3. Ước tính duration_minutes nếu người dùng không nói rõ."""),
#         ("user", "{input}")
#     ])
    
#     chain = prompt | structured_llm
#     return chain.invoke({"input": user_input})
# backend/app/agent/parser.py


def parse_multi_tasks(user_input: str):
    llm = ChatOpenAI(model="gpt-4o", temperature=0.2)
    structured_llm = llm.with_structured_output(TaskBriefList)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", PARSER_SYSTEM_PROMPT),
        ("user", "{input}")
    ])
    
    chain = prompt | structured_llm
    return chain.invoke({"input": user_input})