// services/taskService.ts

import api from './api';
import type { ConversionTask } from '@/types/task';
import type { TaskResponse, TaskListResponse } from '@/types/api';
import type { TaskListParams } from '@/types/api';

export async function getTask(taskId: string): Promise<ConversionTask> {
  const response = await api.get<TaskResponse>(`/tasks/${taskId}`);
  return response.data.task;
}

export async function getTaskList(params?: TaskListParams): Promise<TaskListResponse> {
  const response = await api.get<TaskListResponse>('/tasks', { params });
  return response.data;
}

export async function deleteTask(taskId: string): Promise<void> {
  await api.delete(`/tasks/${taskId}`);
}

export async function checkHealth(): Promise<{ status: string; version: string }> {
  const response = await api.get('/health');
  return response.data;
}
