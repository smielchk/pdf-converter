// types/task.ts

export type TaskStatus = 'pending' | 'processing' | 'completed' | 'failed';
export type TargetFormat = 'docx' | 'pptx';
export type ConversionStage = 'parsing' | 'converting' | 'generating';

export interface ConversionTask {
  id: string;
  original_filename: string;
  output_filename: string | null;
  target_format: TargetFormat;
  status: TaskStatus;
  progress: number;
  page_count: number | null;
  file_size: number;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  expires_at: string;
  download_url: string | null;
}

export interface FileItem {
  id: string;
  file: File;
  name: string;
  size: number;
  pageCount: number | null;
  targetFormat: TargetFormat;
  status: 'pending' | 'uploading' | 'uploaded' | 'converting' | 'completed' | 'failed';
  progress: number;
  stage: ConversionStage;
  message: string;
  error: string | null;
  taskId: string | null;
  outputFilename: string | null;
  thumbnailUrl: string | null;
}

export interface TaskProgress {
  taskId: string;
  status: TaskStatus;
  progress: number;
  stage: ConversionStage;
  message: string;
}

export interface HistoryFilter {
  status?: TaskStatus;
  format?: TargetFormat;
  search?: string;
}
