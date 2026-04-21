// services/convertService.ts

import api from './api';
import type { AxiosProgressEvent } from 'axios';
import type { ConversionTask, TargetFormat } from '@/types/task';
import type { TaskResponse, BatchConvertResponse } from '@/types/api';

export async function uploadAndConvert(
  file: File,
  targetFormat: TargetFormat,
  onUploadProgress?: (event: AxiosProgressEvent) => void
): Promise<ConversionTask> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('target_format', targetFormat);

  const response = await api.post<TaskResponse>('/convert', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress,
  });

  return response.data.task;
}

export async function batchConvert(
  files: File[],
  targetFormat: TargetFormat,
  onUploadProgress?: (event: AxiosProgressEvent) => void
): Promise<ConversionTask[]> {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append('files', file);
  });
  formData.append('target_format', targetFormat);

  const response = await api.post<BatchConvertResponse>('/convert/batch', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress,
  });

  return response.data.tasks;
}

export function getDownloadUrl(taskId: string): string {
  return `/api/v1/tasks/${taskId}/download`;
}

export function getBatchDownloadUrl(taskIds: string[]): string {
  return `/api/v1/tasks/batch-download?task_ids=${taskIds.join(',')}`;
}

export function getThumbnailUrl(taskId: string): string {
  return `/api/v1/tasks/${taskId}/thumbnail`;
}
