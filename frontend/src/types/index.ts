// src/types/index.ts

export interface TaskBriefInfo {
  title: string;
  requirement: string;
}

export interface Task {
  id: number;
  title: string;
  priority: number;
  label?: string;
  duration_minutes: number;
  time_preference?: string;
  start_time?: string; 
  end_time?: string;   
  status: 'pending' | 'proposed' | 'confirmed';
}

export interface ChatResponse {
  reply: string;
  parsed_tasks?: TaskBriefInfo[]; // Đổi từ tasks?: string[] sang TaskBriefInfo[]
}