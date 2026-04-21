// types/api.ts

import type { ConversionTask, TargetFormat } from './task';

// ========== Request ==========

export interface ConvertFormData {
  file: File;
  target_format: TargetFormat;
}

export interface BatchConvertFormData {
  files: File[];
  target_format: TargetFormat;
}

export interface TaskListParams {
  status?: string;
  limit?: number;
  offset?: number;
}

// ========== Response ==========

export interface TaskResponse {
  task: ConversionTask;
}

export interface TaskListResponse {
  tasks: ConversionTask[];
  total: number;
  limit: number;
  offset: number;
}

export interface BatchConvertResponse {
  tasks: ConversionTask[];
}

export interface HealthResponse {
  status: string;
  version: string;
}

export interface ErrorResponse {
  error: {
    code: string;
    message: string;
    details?: string | null;
  };
}

export interface UploadMetaResponse {
  task_id: string;
  original_filename: string;
  file_size: number;
  page_count: number;
  target_format: TargetFormat;
}
