"use client"
import React, { useState } from 'react';
import FullCalendar from '@fullcalendar/react';
import dayGridPlugin from '@fullcalendar/daygrid';
import timeGridPlugin from '@fullcalendar/timegrid';
import interactionPlugin from '@fullcalendar/interaction';
import { Plus } from 'lucide-react';
import { Task } from '../types';
import { AddTaskModal } from './add-task-modal';
import { EditTaskModal } from './edit-task-modal';

interface CalendarProps {
  events: Task[];
  onCreateTask?: (taskData: {
    title: string;
    start_time: string;
    end_time: string;
    priority: number;
  }) => Promise<Task>;
  onUpdateTask?: (taskId: number, taskData: {
    title: string;
    start_time: string;
    end_time: string;
    priority: number;
  }) => Promise<Task>;
  onDeleteTask?: (taskId: number) => Promise<void>;
}

export const CalendarView = ({ events, onCreateTask, onUpdateTask, onDeleteTask }: CalendarProps) => {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);
  const [lastClickTime, setLastClickTime] = useState(0);

  // 1. Chuyển đổi dữ liệu từ Backend sang định dạng của FullCalendar
  const calendarEvents = events
    .filter(task => task.start_time && task.end_time) // Chỉ hiển thị những task đã có giờ
    .map(task => {
      let color = '#3b82f6'; // Mặc định: Xanh (Confirmed)
      let opacity = '1';
      let borderStyle = 'solid';

      if (task.status === 'proposed') {
        color = '#94a3b8'; // Màu xám cho bản thảo của AI
        opacity = '0.7';
        borderStyle = 'dashed';
      }

      return {
        id: task.id.toString(),
        title: task.title,
        start: task.start_time,
        end: task.end_time,
        extendedProps: { ...task },
        backgroundColor: color,
        borderColor: color,
        textColor: '#ffffff',
        classNames: [task.status === 'proposed' ? 'border-dashed' : ''],
      };
    });

  return (
    <>
      <div className="h-full glass rounded-2xl shadow-2xl overflow-hidden backdrop-blur-md border border-white/20 animate-slide-in-up relative">
        <style>{`
          .fc {
            background: transparent;
            color: inherit;
          }
          .fc .fc-button-primary {
            background-color: rgba(59, 130, 246, 0.8) !important;
            border-color: rgba(59, 130, 246, 0.8) !important;
            border-radius: 0.5rem;
            transition: all 0.3s ease;
          }
          .fc .fc-button-primary:hover {
            background-color: rgba(59, 130, 246, 1) !important;
            transform: scale(1.05);
            box-shadow: 0 0 20px rgba(59, 130, 246, 0.5);
          }
          .fc .fc-button-primary:not(:disabled):active,
          .fc .fc-button-primary:not(:disabled).fc-button-active {
            background-color: rgba(59, 130, 246, 1) !important;
            box-shadow: 0 0 20px rgba(59, 130, 246, 0.5);
          }
          .fc .fc-daygrid-day,
          .fc .fc-col-header-cell,
          .fc .fc-timegrid-slot {
            border-color: rgba(255, 255, 255, 0.1);
            transition: all 0.2s ease;
          }
          .fc .fc-daygrid-day:hover {
            background-color: rgba(59, 130, 246, 0.05);
          }
          .fc .fc-event {
            border-radius: 0.5rem;
            border: none;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            transition: all 0.3s ease;
          }
          .fc .fc-event:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 16px rgba(0, 0, 0, 0.15);
          }
          .fc .fc-event-confirmed {
            background: linear-gradient(135deg, rgb(59, 130, 246) 0%, rgb(99, 102, 241) 100%) !important;
          }
          .fc .fc-event-proposed {
            background: linear-gradient(135deg, rgb(148, 163, 184) 0%, rgb(100, 116, 139) 100%) !important;
            opacity: 0.8;
          }
          .fc .fc-col-header-cell {
            background: linear-gradient(135deg, rgba(59, 130, 246, 0.1) 0%, rgba(168, 85, 247, 0.1) 100%);
            font-weight: 600;
            padding: 1rem 0.5rem;
          }
          .fc .fc-daygrid-day-frame {
            min-height: 6rem;
          }
          .fc .fc-now-indicator {
            background-color: rgb(239, 68, 68);
            border-top: 2px solid rgb(239, 68, 68);
            opacity: 0.8;
          }
          .fc .fc-timegrid-now-indicator-line {
            border-top: 2px solid rgb(239, 68, 68);
              opacity: 0.8;
          }
        `}</style>

        {/* Custom Add Task Button */}
        <div className="absolute bottom-4 right-4 z-10 md:bottom-6 md:right-6">
          <button
            onClick={() => setIsModalOpen(true)}
            className="flex items-center gap-2 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white px-4 py-2 rounded-xl text-sm font-semibold transition-all duration-300 transform hover:scale-105 shadow-lg hover:shadow-blue-500/50"
          >
            <Plus size={16} />
            Thêm Task
          </button>
        </div>

        <FullCalendar
        plugins={[dayGridPlugin, timeGridPlugin, interactionPlugin]}
        initialView="timeGridWeek"
        headerToolbar={{
          left: 'prev,next today',
          center: 'title',
          right: 'dayGridMonth,timeGridWeek,timeGridDay'
        }}
        events={calendarEvents}
        height="100%"
        nowIndicator={true}
        editable={true}
        selectable={true}
        eventTimeFormat={{
          hour: '2-digit',
          minute: '2-digit',
          meridiem: false,
          hour12: false
        }}
        eventClick={(info) => {
          const now = Date.now();
          const isDoubleClick = now - lastClickTime < 300;
          setLastClickTime(now);

          if (isDoubleClick) {
            // Double-click: open edit modal
            const task = events.find(t => t.id.toString() === info.event.id);
            if (task) {
              setSelectedTask(task);
              setIsEditModalOpen(true);
            }
          }
        }}
      />

      {/* Chú thích màu sắc (Legend) */}
      <div className="p-4 border-t border-white/20 backdrop-blur-md bg-gradient-to-r from-white/50 to-purple-50/50 dark:from-slate-800/40 dark:to-purple-900/20 flex gap-6 text-sm animate-fade-in">
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 bg-gradient-to-br from-blue-400 to-blue-600 rounded shadow-lg"></div>
          <span className="font-medium">Đã xác nhận</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 bg-gradient-to-br from-slate-300 to-slate-500 rounded shadow-lg opacity-75"></div>
          <span className="font-medium">AI đề xuất (Draft)</span>
        </div>
      </div>
      </div>

      {/* Add Task Modal */}
      {onCreateTask && (
        <AddTaskModal
          isOpen={isModalOpen}
          onClose={() => setIsModalOpen(false)}
          onSubmit={onCreateTask}
        />
      )}

      {/* Edit Task Modal */}
      {onUpdateTask && onDeleteTask && (
        <EditTaskModal
          isOpen={isEditModalOpen}
          task={selectedTask}
          onClose={() => {
            setIsEditModalOpen(false);
            setSelectedTask(null);
          }}
          onSubmit={onUpdateTask}
          onDelete={onDeleteTask}
        />
      )}
    </>
  );
};