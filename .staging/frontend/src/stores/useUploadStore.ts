// stores/useUploadStore.ts

import { create } from 'zustand';
import type { FileItem, TargetFormat, ConversionStage } from '@/types/task';
import { useAppStore } from './useAppStore';

interface UploadState {
  files: FileItem[];
  isUploading: boolean;
  uploadProgress: number;

  // Actions
  addFiles: (files: File[]) => FileItem[];
  removeFile: (id: string) => void;
  setTargetFormat: (id: string, format: TargetFormat) => void;
  setAllFormats: (format: TargetFormat) => void;
  clearFiles: () => void;
  setUploading: (uploading: boolean) => void;
  setUploadProgress: (progress: number) => void;
  updateFileItem: (id: string, updates: Partial<FileItem>) => void;
}

function generateId(): string {
  return crypto.randomUUID();
}

export const useUploadStore = create<UploadState>((set, get) => ({
  files: [],
  isUploading: false,
  uploadProgress: 0,

  addFiles: (incomingFiles) => {
    const { files } = get();
    const { maxFileSize, maxBatchSize } = useAppStore.getState();
    const added: FileItem[] = [];

    for (const file of incomingFiles) {
      if (files.length + added.length >= maxBatchSize) {
        useAppStore.getState().addToast({
          type: 'warning',
          message: `最多支持 ${maxBatchSize} 个文件`,
        });
        break;
      }

      // Validate type
      if (!file.name.toLowerCase().endsWith('.pdf')) {
        useAppStore.getState().addToast({
          type: 'error',
          message: `"${file.name}" 不是 PDF 文件`,
        });
        continue;
      }

      // Validate size
      if (file.size > maxFileSize) {
        useAppStore.getState().addToast({
          type: 'error',
          message: `"${file.name}" 超过 50MB 限制`,
        });
        continue;
      }

      // Duplicate check
      if (files.some((f) => f.name === file.name && f.size === file.size)) {
        continue;
      }

      added.push({
        id: generateId(),
        file,
        name: file.name,
        size: file.size,
        pageCount: null,
        targetFormat: 'docx',
        status: 'pending',
        progress: 0,
        stage: 'parsing' as ConversionStage,
        message: '等待上传',
        error: null,
        taskId: null,
        outputFilename: null,
        thumbnailUrl: null,
      });
    }

    if (added.length > 0) {
      set({ files: [...files, ...added] });
    }

    return added;
  },

  removeFile: (id) => {
    set((state) => ({
      files: state.files.filter((f) => f.id !== id),
    }));
  },

  setTargetFormat: (id, format) => {
    set((state) => ({
      files: state.files.map((f) =>
        f.id === id && f.status === 'pending' ? { ...f, targetFormat: format } : f
      ),
    }));
  },

  setAllFormats: (format) => {
    set((state) => ({
      files: state.files.map((f) =>
        f.status === 'pending' ? { ...f, targetFormat: format } : f
      ),
    }));
  },

  clearFiles: () => {
    set({ files: [], isUploading: false, uploadProgress: 0 });
  },

  setUploading: (uploading) => {
    set({ isUploading: uploading });
  },

  setUploadProgress: (progress) => {
    set({ uploadProgress: progress });
  },

  updateFileItem: (id, updates) => {
    set((state) => ({
      files: state.files.map((f) => (f.id === id ? { ...f, ...updates } : f)),
    }));
  },
}));
