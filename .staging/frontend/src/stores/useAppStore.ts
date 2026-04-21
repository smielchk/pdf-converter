// stores/useAppStore.ts

import { create } from 'zustand';

export interface Toast {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  message: string;
  duration?: number;
}

interface AppState {
  // Config
  maxFileSize: number;
  maxBatchSize: number;
  supportedFormats: string[];

  // UI State
  toasts: Toast[];
  isPreviewOpen: boolean;
  previewFile: {
    name: string;
    type: 'pdf' | 'docx' | 'pptx';
    url?: string;
    taskId?: string;
  } | null;

  // Actions
  addToast: (toast: Omit<Toast, 'id'>) => void;
  removeToast: (id: string) => void;
  openPreview: (file: { name: string; type: 'pdf' | 'docx' | 'pptx'; url?: string; taskId?: string }) => void;
  closePreview: () => void;
}

let toastCounter = 0;

export const useAppStore = create<AppState>((set) => ({
  maxFileSize: 50 * 1024 * 1024,
  maxBatchSize: 10,
  supportedFormats: ['docx', 'pptx'],

  toasts: [],
  isPreviewOpen: false,
  previewFile: null,

  addToast: (toast) => {
    const id = `toast-${++toastCounter}`;
    set((state) => ({
      toasts: [...state.toasts, { ...toast, id }],
    }));

    const duration = toast.duration ?? 4000;
    if (duration > 0) {
      setTimeout(() => {
        set((state) => ({
          toasts: state.toasts.filter((t) => t.id !== id),
        }));
      }, duration);
    }
  },

  removeToast: (id) => {
    set((state) => ({
      toasts: state.toasts.filter((t) => t.id !== id),
    }));
  },

  openPreview: (file) => {
    set({
      isPreviewOpen: true,
      previewFile: file,
    });
  },

  closePreview: () => {
    set({
      isPreviewOpen: false,
      previewFile: null,
    });
  },
}));
