// services/wsService.ts

import type { WSMessage } from '@/types/ws';

function buildWsUrl(taskId: string): string {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const host = window.location.host;
  return `${protocol}//${host}/ws/progress/${taskId}`;
}

export class WSService {
  private ws: WebSocket | null = null;
  private taskId: string;
  private reconnectAttempts = 0;
  private maxRetries: number;
  private baseInterval: number;
  private isClosed = false;
  private pingTimer: ReturnType<typeof setInterval> | null = null;

  private onMessage: (msg: WSMessage) => void;
  private onOpen?: () => void;
  private onClose?: () => void;
  private onError?: (error: Event) => void;

  constructor(options: {
    taskId: string;
    onMessage: (msg: WSMessage) => void;
    onOpen?: () => void;
    onClose?: () => void;
    onError?: (error: Event) => void;
    maxRetries?: number;
    reconnectInterval?: number;
  }) {
    this.taskId = options.taskId;
    this.onMessage = options.onMessage;
    this.onOpen = options.onOpen;
    this.onClose = options.onClose;
    this.onError = options.onError;
    this.maxRetries = options.maxRetries ?? 3;
    this.baseInterval = options.reconnectInterval ?? 2000;

    this.connect();
  }

  private connect(): void {
    if (this.isClosed) return;

    try {
      this.ws = new WebSocket(buildWsUrl(this.taskId));

      this.ws.onopen = () => {
        this.reconnectAttempts = 0;
        this.onOpen?.();
        this.startPing();
      };

      this.ws.onmessage = (event) => {
        try {
          const data: WSMessage = JSON.parse(event.data);
          this.onMessage(data);
        } catch {
          // Ignore non-JSON messages (e.g., pong)
        }
      };

      this.ws.onclose = () => {
        this.stopPing();
        this.onClose?.();

        if (!this.isClosed && this.reconnectAttempts < this.maxRetries) {
          const delay = this.baseInterval * Math.pow(2, this.reconnectAttempts);
          this.reconnectAttempts++;
          setTimeout(() => this.connect(), delay);
        }
      };

      this.ws.onerror = (event) => {
        this.onError?.(event);
      };
    } catch {
      // Connection failed, retry logic handled by onclose
    }
  }

  private startPing(): void {
    this.stopPing();
    this.pingTimer = setInterval(() => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        this.ws.send('ping');
      }
    }, 30_000);
  }

  private stopPing(): void {
    if (this.pingTimer) {
      clearInterval(this.pingTimer);
      this.pingTimer = null;
    }
  }

  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }

  get reconnectCount(): number {
    return this.reconnectAttempts;
  }

  close(): void {
    this.isClosed = true;
    this.stopPing();
    if (this.ws) {
      this.ws.onclose = null;
      this.ws.close();
      this.ws = null;
    }
  }
}
