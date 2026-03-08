"use client"
import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, CalendarDays, Loader2, CheckSquare } from 'lucide-react';

interface Message {
  role: 'user' | 'ai';
  text: string;
}

interface ChatPanelProps {
  messages: Message[];
  onSendMessage: (msg: string) => void;
  onGenerate: () => void;
  onConfirmAll: () => void;
  isLoading: boolean;
}

export const ChatPanel = ({ messages, onSendMessage, onGenerate, onConfirmAll, isLoading }: ChatPanelProps) => {
  const [input, setInput] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = 'auto';
    const lineHeight = parseInt(getComputedStyle(el).lineHeight) || 24;
    const maxHeight = lineHeight * 4 + 24; // 4 lines + padding
    el.style.height = Math.min(el.scrollHeight, maxHeight) + 'px';
  }, [input]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (input.trim() && !isLoading) {
      onSendMessage(input);
      setInput("");
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (input.trim() && !isLoading) {
        onSendMessage(input);
        setInput("");
      }
    }
  };

  return (
    <div className="flex flex-col h-full glass rounded-2xl m-2 shadow-2xl overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-white/20 backdrop-blur-md bg-gradient-to-r from-blue-400/20 to-purple-400/20 flex justify-between items-center animate-slide-in-down gap-2">
        <h2 className="font-bold flex items-center gap-2 text-slate-700 dark:text-purple-300 text-lg">
          <Bot className="text-blue-600 dark:text-blue-400 animate-pulse" size={24} />
          Planner Agent
        </h2>
        <div className="flex gap-2">
          <button
            onClick={() => onConfirmAll()}
            disabled={isLoading}
            className="flex items-center gap-2 bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-700 hover:to-emerald-700 text-white px-4 py-2 rounded-xl text-sm font-semibold transition-all duration-300 transform hover:scale-105 disabled:opacity-50 disabled:scale-100 shadow-lg hover:shadow-green-500/50"
          >
            {isLoading ? <Loader2 className="animate-spin" size={16} /> : <CheckSquare size={16} />}
            Xác nhận tất cả
          </button>
          <button
            onClick={() => onGenerate()}
            disabled={isLoading}
            className="flex items-center gap-2 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white px-4 py-2 rounded-xl text-sm font-semibold transition-all duration-300 transform hover:scale-105 disabled:opacity-50 disabled:scale-100 shadow-lg hover:shadow-blue-500/50"
          >
            {isLoading ? <Loader2 className="animate-spin" size={16} /> : <CalendarDays size={16} />}
            Xếp lịch
          </button>
        </div>
      </div>

      {/* Tin nhắn */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.length === 0 && (
          <div className="text-center text-slate-400 dark:text-slate-500 mt-10 text-sm animate-fade-in">
            Hãy thử: "Tuần sau mình muốn tập gym 3 buổi tối..."
          </div>
        )}
        {messages.map((msg, idx) => (
          <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'} animate-slide-in-up`}>
            <div className={`max-w-[85%] p-3.5 rounded-2xl text-sm backdrop-blur-sm transition-all duration-300 hover:scale-105 origin-center ${
              msg.role === 'user'
                ? 'bg-gradient-to-br from-blue-500 to-blue-600 text-white rounded-tr-none shadow-lg shadow-blue-500/30 hover:shadow-blue-500/50'
                : 'glass dark:bg-slate-700/40 text-slate-700 dark:text-slate-200 rounded-tl-none shadow-md'
            }`}>
              <div className="flex items-center gap-2 mb-1 opacity-70">
                {msg.role === 'user' ? <User size={12} /> : <Bot size={12} />}
                <span className="text-[10px] font-bold uppercase">
                  {msg.role === 'user' ? 'Bạn' : 'AI Agent'}
                </span>
              </div>
              <span className="whitespace-pre-wrap">{msg.text}</span>
            </div>
          </div>
        ))}
      </div>

      {/* Ô nhập liệu */}
      <form onSubmit={handleSubmit} className="p-4 border-t border-white/20 backdrop-blur-md bg-gradient-to-r from-white/50 to-purple-50/50 dark:from-slate-800/40 dark:to-purple-900/20">
        <div className="relative group">
          <textarea
            ref={textareaRef}
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={isLoading ? "AI đang suy nghĩ..." : "Nhập yêu cầu tại đây..."}
            disabled={isLoading}
            className="w-full pl-4 pr-12 py-3 glass dark:bg-slate-700/40 text-slate-900 dark:text-white placeholder-slate-500 dark:placeholder-slate-400 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-0 transition-all duration-300 disabled:opacity-60 resize-none overflow-y-auto"
          />
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="absolute right-2 bottom-2 p-2 text-blue-600 dark:text-blue-400 hover:bg-blue-100 dark:hover:bg-blue-500/30 rounded-lg transition-all duration-300 disabled:text-slate-300 disabled:hover:bg-transparent transform hover:scale-110"
          >
            <Send size={20} />
          </button>
        </div>
      </form>
    </div>
  );
};