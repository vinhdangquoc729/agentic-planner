"use client"
import React, { useState, useEffect } from 'react';
import { Edit2, X, Loader2, Trash2 } from 'lucide-react';
import { Task } from '../types';

interface EditTaskModalProps {
  isOpen: boolean;
  task: Task | null;
  onClose: () => void;
  onSubmit: (taskId: number, taskData: {
    title: string;
    start_time: string;
    end_time: string;
    priority: number;
  }) => Promise<Task>;
  onDelete: (taskId: number) => Promise<void>;
}

// Helper function to convert Date to datetime-local format (local time, not UTC)
const formatDateTimeLocal = (dateString: string): string => {
  const date = new Date(dateString);

  // Format using local time, not UTC
  const pad = (n: number) => String(n).padStart(2, '0');
  const year = date.getFullYear();
  const month = pad(date.getMonth() + 1);
  const day = pad(date.getDate());
  const hours = pad(date.getHours());
  const minutes = pad(date.getMinutes());

  return `${year}-${month}-${day}T${hours}:${minutes}`;
};

export const EditTaskModal = ({ isOpen, task, onClose, onSubmit, onDelete }: EditTaskModalProps) => {
  const [title, setTitle] = useState("");
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");
  const [priority, setPriority] = useState("3");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);

  // Load task data when modal opens
  useEffect(() => {
    if (task) {
      setTitle(task.title);
      setPriority(task.priority.toString());

      // Convert datetime to datetime-local format (using local time)
      if (task.start_time) {
        setStartTime(formatDateTimeLocal(task.start_time));
      }

      if (task.end_time) {
        setEndTime(formatDateTimeLocal(task.end_time));
      }

      setError("");
      setSuccess(false);
    }
  }, [task, isOpen]);

  const resetForm = () => {
    setTitle("");
    setStartTime("");
    setEndTime("");
    setPriority("3");
    setError("");
    setSuccess(false);
  };

  const handleClose = () => {
    resetForm();
    onClose();
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (!task) return;

    // Validation
    if (!title.trim()) {
      setError("Vui lòng nhập tiêu đề task");
      return;
    }

    if (!startTime) {
      setError("Vui lòng nhập thời gian bắt đầu");
      return;
    }

    if (!endTime) {
      setError("Vui lòng nhập thời gian kết thúc");
      return;
    }

    const start = new Date(startTime);
    const end = new Date(endTime);

    if (start >= end) {
      setError("Thời gian kết thúc phải sau thời gian bắt đầu");
      return;
    }

    const priorityNum = parseInt(priority);
    if (priorityNum < 1 || priorityNum > 5) {
      setError("Độ ưu tiên phải từ 1 đến 5");
      return;
    }

    try {
      setIsLoading(true);
      await onSubmit(task.id, {
        title: title.trim(),
        start_time: startTime,
        end_time: endTime,
        priority: priorityNum,
      });

      setSuccess(true);
      setTimeout(() => {
        resetForm();
        onClose();
      }, 1000);
    } catch (err: any) {
      setError(err.message || "Có lỗi xảy ra khi cập nhật task");
    } finally {
      setIsLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!task) return;

    try {
      setIsLoading(true);
      await onDelete(task.id);
      setTimeout(() => {
        resetForm();
        onClose();
      }, 500);
    } catch (err: any) {
      setError(err.message || "Có lỗi xảy ra khi xóa task");
      setShowDeleteConfirm(false);
    } finally {
      setIsLoading(false);
    }
  };

  if (!isOpen || !task) return null;

  return (
    <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-fade-in">
      <div className="w-full max-w-md glass rounded-2xl shadow-2xl p-6 animate-slide-in-up border border-white/20">
        {/* Header */}
        <div className="flex justify-between items-center mb-6">
          <h2 className="flex items-center gap-2 font-bold text-slate-700 dark:text-purple-300 text-lg">
            <Edit2 size={20} className="text-blue-600" />
            Chỉnh Sửa Task
          </h2>
          <button
            onClick={handleClose}
            className="p-1 hover:bg-white/20 rounded-lg transition-all"
          >
            <X size={20} className="text-slate-600 dark:text-slate-400" />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Error Message */}
          {error && (
            <div className="p-3 bg-red-500/20 border border-red-500/50 rounded-lg text-red-600 dark:text-red-400 text-sm animate-slide-in-up">
              {error}
            </div>
          )}

          {/* Success Message */}
          {success && (
            <div className="p-3 bg-green-500/20 border border-green-500/50 rounded-lg text-green-600 dark:text-green-400 text-sm animate-slide-in-up">
              ✓ Task được cập nhật thành công!
            </div>
          )}

          {/* Title Input */}
          <div>
            <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-2">
              Tiêu đề Task <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Nhập tiêu đề task..."
              disabled={isLoading}
              className="w-full px-4 py-2 glass dark:bg-slate-700/40 text-slate-900 dark:text-white placeholder-slate-500 dark:placeholder-slate-400 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 transition-all disabled:opacity-60"
            />
          </div>

          {/* Start Time Input */}
          <div>
            <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-2">
              Thời gian bắt đầu <span className="text-red-500">*</span>
            </label>
            <input
              type="datetime-local"
              value={startTime}
              onChange={(e) => setStartTime(e.target.value)}
              disabled={isLoading}
              className="w-full px-4 py-2 glass dark:bg-slate-700/40 text-slate-900 dark:text-white placeholder-slate-500 dark:placeholder-slate-400 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 transition-all disabled:opacity-60"
            />
          </div>

          {/* End Time Input */}
          <div>
            <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-2">
              Thời gian kết thúc <span className="text-red-500">*</span>
            </label>
            <input
              type="datetime-local"
              value={endTime}
              onChange={(e) => setEndTime(e.target.value)}
              disabled={isLoading}
              className="w-full px-4 py-2 glass dark:bg-slate-700/40 text-slate-900 dark:text-white placeholder-slate-500 dark:placeholder-slate-400 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 transition-all disabled:opacity-60"
            />
          </div>

          {/* Priority Input */}
          <div>
            <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-2">
              Độ ưu tiên (1-5) <span className="text-red-500">*</span>
            </label>
            <select
              value={priority}
              onChange={(e) => setPriority(e.target.value)}
              disabled={isLoading}
              className="w-full px-4 py-2 glass dark:bg-slate-700/40 text-slate-900 dark:text-white rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 transition-all disabled:opacity-60"
            >
              <option value="1">1 - Thấp</option>
              <option value="2">2 - Bình thường</option>
              <option value="3">3 - Trung bình</option>
              <option value="4">4 - Cao</option>
              <option value="5">5 - Rất cao</option>
            </select>
          </div>

          {/* Action Buttons */}
          <div className="flex gap-3 mt-6">
            <button
              type="button"
              onClick={handleClose}
              disabled={isLoading}
              className="flex-1 px-4 py-2 border border-slate-300 dark:border-slate-600 text-slate-700 dark:text-slate-300 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700/50 transition-all disabled:opacity-60 font-medium"
            >
              Hủy
            </button>
            <button
              type="button"
              onClick={() => setShowDeleteConfirm(true)}
              disabled={isLoading}
              className="flex items-center justify-center gap-2 bg-gradient-to-r from-red-600 to-pink-600 hover:from-red-700 hover:to-pink-700 text-white px-4 py-2 rounded-lg text-sm font-semibold transition-all duration-300 transform hover:scale-105 disabled:opacity-50 disabled:scale-100 shadow-lg hover:shadow-red-500/50"
            >
              <Trash2 size={16} />
              Xóa
            </button>
            <button
              type="submit"
              disabled={isLoading}
              className="flex-1 flex items-center justify-center gap-2 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white px-4 py-2 rounded-lg text-sm font-semibold transition-all duration-300 transform hover:scale-105 disabled:opacity-50 disabled:scale-100 shadow-lg hover:shadow-blue-500/50"
            >
              {isLoading ? (
                <>
                  <Loader2 size={16} className="animate-spin" />
                  Đang cập nhật...
                </>
              ) : (
                <>
                  <Edit2 size={16} />
                  Cập nhật Task
                </>
              )}
            </button>
          </div>
        </form>

        {/* Delete Confirmation Dialog */}
        {showDeleteConfirm && (
          <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-fade-in">
            <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-2xl p-6 max-w-sm animate-slide-in-up border border-white/20">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white mb-2">
                Xóa Task?
              </h3>
              <p className="text-slate-600 dark:text-slate-300 mb-6">
                Bạn có chắc muốn xóa "{title}" không? Hành động này không thể hoàn tác.
              </p>
              <div className="flex gap-3">
                <button
                  onClick={() => setShowDeleteConfirm(false)}
                  disabled={isLoading}
                  className="flex-1 px-4 py-2 border border-slate-300 dark:border-slate-600 text-slate-700 dark:text-slate-300 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-700/50 transition-all disabled:opacity-60 font-medium"
                >
                  Hủy
                </button>
                <button
                  onClick={handleDelete}
                  disabled={isLoading}
                  className="flex-1 flex items-center justify-center gap-2 bg-gradient-to-r from-red-600 to-pink-600 hover:from-red-700 hover:to-pink-700 text-white px-4 py-2 rounded-lg text-sm font-semibold transition-all duration-300 disabled:opacity-50 shadow-lg hover:shadow-red-500/50"
                >
                  {isLoading ? (
                    <>
                      <Loader2 size={16} className="animate-spin" />
                      Đang xóa...
                    </>
                  ) : (
                    <>
                      <Trash2 size={16} />
                      Xóa
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
