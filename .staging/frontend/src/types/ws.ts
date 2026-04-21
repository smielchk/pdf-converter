// types/ws.ts

import type { ConversionStage, TaskStatus } from './task';

export interface WSProgressMessage {
  type: 'progress';
  task_id: string;
  status: 'processing';
  progress: number;
  stage: ConversionStage;
  message: string;
}

export interface WSCompleteMessage {
  type: 'complete';
  task_id: string;
  status: 'completed';
  progress: 100;
  output_filename: string;
  download_url: string;
}

export interface WSErrorMessage {
  type: 'error';
  task_id: string;
  status: 'failed';
  error: string;
}

export type WSMessage = WSProgressMessage | WSCompleteMessage | WSErrorMessage;

export function isWSProgressMessage(msg: WSMessage): msg is WSProgressMessage {
  return msg.type === 'progress';
}

export function isWSCompleteMessage(msg: WSMessage): msg is WSCompleteMessage {
  return msg.type === 'complete';
}

export function isWSErrorMessage(msg: WSMessage): msg is WSErrorMessage {
  return msg.type === 'error';
}
