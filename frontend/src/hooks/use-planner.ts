import { useState, useEffect, useCallback } from 'react';
import { apiService } from '../services/api';
import { Task, TaskBriefInfo } from '../types';

export const usePlanner = () => {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(false);
  const [isScheduling, setIsScheduling] = useState(false); // Trạng thái riêng khi Agent đang xếp lịch
  const [messages, setMessages] = useState<{role: 'user' | 'ai', text: string}[]>([]);
  const [pendingBriefs, setPendingBriefs] = useState<TaskBriefInfo[]>([]); // Danh sách tóm tắt của các task đang ở trạng thái Pending để gửi cho Agent
  
  // 1. Hàm lấy danh sách task từ Server
  const fetchTasks = useCallback(async () => {
    try {
      setLoading(true);
      const data = await apiService.getTasks();
      setTasks(data);
    } catch (error) {
      console.error("Lỗi khi lấy task:", error);
    } finally {
      setLoading(false);
    }
  }, []);

  // Tự động load task khi vừa vào app
  useEffect(() => {
    fetchTasks();
  }, [fetchTasks]);

  // 2. Hàm gửi tin nhắn cho AI để bóc tách task
  const sendMessage = async (text: string) => {
    // Thêm tin nhắn của người dùng vào UI ngay lập tức
    setMessages(prev => [...prev, { role: 'user', text }]);
    
    try {
      setLoading(true);
      const response = await apiService.sendChat(text);
      
      // Thêm phản hồi của AI vào UI
      setMessages(prev => [...prev, { role: 'ai', text: response.reply }]);
      
      if (response.parsed_tasks && response.parsed_tasks.length > 0) {
        setPendingBriefs(prev => [...prev, ...response.parsed_tasks!]); // Cập nhật danh sách tóm tắt task Pending để chuẩn bị cho bước xếp lịch
      }

      // Refresh lại danh sách task vì AI vừa thêm task mới vào DB
      await fetchTasks();
    } catch (error) {
      setMessages(prev => [...prev, { role: 'ai', text: "Xin lỗi, tôi gặp lỗi khi xử lý yêu cầu." }]);
    } finally {
      setLoading(false);
    }
  };

  // 3. Hàm kích hoạt Agent xếp lịch (Generate Schedule)
  const startScheduling = async (rules?: string) => {
    setIsScheduling(true);
    setMessages(prev => [...prev, { role: 'ai', text: "Đang phân tích lịch trình... Vui lòng đợi." }]);
    
    try {
      console.log("Đang gọi API /generate-schedule với rules:", rules); // Thêm dòng này
      const result = await apiService.generateSchedule(pendingBriefs, rules);
      console.log("Kết quả Agent:", result); // Thêm dòng này
      
      setMessages(prev => [...prev, { role: 'ai', text: "Đã xếp lịch xong! Hãy kiểm tra các ô màu xám." }]);
      setPendingBriefs([]); // Clear danh sách tóm tắt sau khi xếp lịch xong
      await fetchTasks();
    } catch (error: any) {
      // Dòng này cực kỳ quan trọng để debug:
      console.error("LỖI KHI XẾP LỊCH:", error.response?.data || error.message);
      
      setMessages(prev => [...prev, { role: 'ai', text: `Quá trình xếp lịch gặp sự cố: ${error.message}` }]);
    } finally {
      setIsScheduling(false);
    }
  };

  // 4. Hàm tạo task mới trực tiếp (không thông qua AI)
  const createTask = async (taskData: {
    title: string;
    start_time: string;
    end_time: string;
    priority: number;
  }): Promise<Task> => {
    try {
      const newTask = await apiService.createTask(taskData);
      await fetchTasks(); // Refresh danh sách task
      return newTask;
    } catch (error) {
      console.error("Lỗi khi tạo task:", error);
      throw error;
    }
  };

  // 5. Hàm xác nhận tất cả task từ proposed thành confirmed
  const confirmAllTasks = async () => {
    try {
      const result = await apiService.confirmAllTasks();
      await fetchTasks(); // Refresh danh sách task
      return result;
    } catch (error) {
      console.error("Lỗi khi xác nhận tất cả task:", error);
      throw error;
    }
  };

  // 6. Hàm cập nhật thông tin task
  const updateTask = async (taskId: number, taskData: {
    title: string;
    start_time: string;
    end_time: string;
    priority: number;
  }): Promise<Task> => {
    try {
      const updatedTask = await apiService.updateTask(taskId, taskData);
      await fetchTasks(); // Refresh danh sách task
      return updatedTask;
    } catch (error) {
      console.error("Lỗi khi cập nhật task:", error);
      throw error;
    }
  };

  // 7. Hàm xóa task
  const deleteTask = async (taskId: number): Promise<void> => {
    try {
      await apiService.deleteTask(taskId);
      await fetchTasks(); // Refresh danh sách task
    } catch (error) {
      console.error("Lỗi khi xóa task:", error);
      throw error;
    }
  };

  return {
    tasks,
    loading,
    isScheduling,
    messages,
    sendMessage,
    startScheduling,
    refreshTasks: fetchTasks,
    createTask,
    confirmAllTasks,
    updateTask,
    deleteTask
  };
};