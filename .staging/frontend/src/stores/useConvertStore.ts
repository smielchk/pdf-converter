// stores/useConvertStore.ts

import { create } from 'zustand';
import type { TaskProgress, TaskStatus, ConversionStage } from '@/types/task';

interface ConvertState {
  activeTasks: Map<string, TaskProgress>;

  // Actions
  addActiveTask: (taskId: string) => void;
  updateTaskProgress: (taskId: string, progress: number, stage: ConversionStage, message: string) => void;
  completeTask: (taskId: string, outputFilename: string) => void;
  failTask: (taskId: string, error: string) => void;
  removeTask: (taskId: string) => void;
  clearCompleted: () => void;
  clearAll: () => void;
  getTask: (taskId: string) => TaskProgress | undefined;
}

export const useConvertStore = create<ConvertState>((set, get) => ({
  activeTasks: new Map(),

  addActiveTask: (taskId) => {
    set((state) => {
      const newMap = new Map(state.activeTasks);
      newMap.set(taskId, {
        taskId,
        status: 'pending',
        progress: 0,
        stage: 'parsing',
        message: '等待处理...',
      });
      return { activeTasks: newMap };
    });
  },

  updateTaskProgress: (taskId, progress, stage, message) => {
    set((state) => {
      const newMap = new Map(state.activeTasks);
      const existing = newMap.get(taskId);
      if (existing) {
        newMap.set(taskId, {
          ...existing,
          status: 'processing',
          progress,
          stage,
          message,
        });
      }
      return { activeTasks: newMap };
    });
  },

  completeTask: (taskId, outputFilename) => {
    set((state) => {
      const newMap = new Map(state.activeTasks);
      const existing = newMap.get(taskId);
      if (existing) {
        newMap.set(taskId, {
          ...existing,
          status: 'completed',
          progress: 100,
          stage: 'generating',
          message: '转换完成！',
        });
      }
      return { activeTasks: newMap };
    });
  },

  failTask: (taskId, error) => {
    set((state) => {
      const newMap = new Map(state.activeTasks);
      const existing = newMap.get(taskId);
      if (existing) {
        newMap.set(taskId, {
          ...existing,
          status: 'failed',
          message: error,
        });
      }
      return { activeTasks: newMap };
    });
  },

  removeTask: (taskId) => {
    set((state) => {
      const newMap = new Map(state.activeTasks);
      newMap.delete(taskId);
      return { activeTasks: newMap };
    });
  },

  clearCompleted: () => {
    set((state) => {
      const newMap = new Map(state.activeTasks);
      for (const [id, task] of newMap) {
        if (task.status === 'completed') {
          newMap.delete(id);
        }
      }
      return { activeTasks: newMap };
    });
  },

  clearAll: () => {
    set({ activeTasks: new Map() });
  },

  getTask: (taskId) => {
    return get().activeTasks.get(taskId);
  },
}));
