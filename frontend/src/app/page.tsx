// src/app/page.tsx
"use client"
import { usePlanner } from '../hooks/use-planner';
import { ChatPanel } from '../components/chat-panel';
import { CalendarView } from '../components/calendar-view';

export default function Dashboard() {
  const { tasks, messages, sendMessage, startScheduling, loading, isScheduling, createTask, confirmAllTasks, updateTask, deleteTask } = usePlanner();

  return (
    <div className="flex h-screen overflow-hidden bg-gradient-to-br from-blue-50 via-purple-50 to-pink-50 dark:from-slate-950 dark:via-purple-950 dark:to-slate-950">
      {/* Cột trái: Chat & Quản lý Task */}
      <div className="w-1/3 h-full">
        <ChatPanel
          messages={messages}
          onSendMessage={sendMessage}
          onGenerate={startScheduling}
          onConfirmAll={confirmAllTasks}
          isLoading={loading || isScheduling}
        />
      </div>

      {/* Cột phải: Calendar */}
      <div className="flex-1 h-full p-4">
        <CalendarView events={tasks} onCreateTask={createTask} onUpdateTask={updateTask} onDeleteTask={deleteTask} />
      </div>
    </div>
  );
}