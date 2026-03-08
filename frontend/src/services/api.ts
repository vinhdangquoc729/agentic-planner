import axios from 'axios';
import { Task, ChatResponse, TaskBriefInfo } from '../types';

// Lấy URL từ .env.local hoặc mặc định là localhost:8000
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const apiService = {
  // 1. Lấy danh sách task (để hiển thị lên lịch và danh sách chờ)
  getTasks: async (): Promise<Task[]> => {
    const response = await apiClient.get('/tasks');
    return response.data;
  },

  // 2. Gửi câu chat để AI bóc tách task (Input tự nhiên)
  sendChat: async (message: string): Promise<ChatResponse> => {
    const response = await apiClient.post('/chat', { message });
    return response.data;
  },

  // 3. Kích hoạt Agent thực hiện vòng lặp xếp lịch cho toàn bộ task Pending
  generateSchedule: async (briefs: TaskBriefInfo[], rules?: string) => {
    const response = await apiClient.post('/generate-schedule', { 
      user_rules: rules || "Try to balance your scheduling.",
      briefs: briefs
    });
    return response.data;
  },

  // 4. (Tùy chọn) Cập nhật trạng thái task khi người dùng chốt lịch
  confirmTask: async (taskId: number) => {
    const response = await apiClient.patch(`/tasks/${taskId}`, { status: 'confirmed' });
    return response.data;
  },

  // 5. Tạo task mới trực tiếp với đầy đủ thông tin
  createTask: async (taskData: {
    title: string;
    start_time: string;
    end_time: string;
    priority: number;
  }): Promise<Task> => {
    const response = await apiClient.post('/tasks', taskData);
    return response.data;
  },

  // 6. Xác nhận tất cả các task từ proposed thành confirmed
  confirmAllTasks: async () => {
    const response = await apiClient.patch('/tasks/confirm-all');
    return response.data;
  },

  // 7. Cập nhật thông tin task
  updateTask: async (taskId: number, taskData: {
    title: string;
    start_time: string;
    end_time: string;
    priority: number;
  }): Promise<Task> => {
    const response = await apiClient.patch(`/tasks/${taskId}`, taskData);
    return response.data;
  },

  // 8. Xóa task
  deleteTask: async (taskId: number): Promise<void> => {
    await apiClient.delete(`/tasks/${taskId}`);
  }
};