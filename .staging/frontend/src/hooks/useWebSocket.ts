import { useEffect, useRef, useCallback } from 'react';
import { WSService } from '@/services/wsService';
import type { WSProgressMessage, WSCompleteMessage, WSErrorMessage } from '@/types/ws';
import { useConvertStore } from '@/stores/useConvertStore';
import { useUploadStore } from '@/stores/useUploadStore';

interface UseWebSocketOptions {
  taskId: string;
  enabled?: boolean;
}

export function useWebSocket({ taskId, enabled = true }: UseWebSocketOptions) {
  const wsRef = useRef<WSService | null>(null);
  const updateTaskProgress = useConvertStore((s) => s.updateTaskProgress);
  const completeTask = useConvertStore((s) => s.completeTask);
  const failTask = useConvertStore((s) => s.failTask);
  const updateFileItem = useUploadStore((s) => s.updateFileItem);
  const files = useUploadStore((s) => s.files);

  // Find the FileItem by taskId
  const getFileItem = useCallback(() => {
    return files.find((f) => f.taskId === taskId);
  }, [files, taskId]);

  useEffect(() => {
    if (!enabled || !taskId) return;

    const handleProgress = (msg: WSProgressMessage) => {
      updateTaskProgress(taskId, msg.progress, msg.stage, msg.message);
      const item = getFileItem();
      if (item) {
        updateFileItem(item.id, {
          status: 'converting',
          progress: msg.progress,
          stage: msg.stage,
          message: msg.message,
        });
      }
    };

    const handleComplete = (msg: WSCompleteMessage) => {
      completeTask(taskId, msg.output_filename);
      const item = getFileItem();
      if (item) {
        updateFileItem(item.id, {
          status: 'completed',
          progress: 100,
          stage: 'generating',
          message: '转换完成！',
          outputFilename: msg.output_filename,
        });
      }
    };

    const handleError = (msg: WSErrorMessage) => {
      failTask(taskId, msg.error);
      const item = getFileItem();
      if (item) {
        updateFileItem(item.id, {
          status: 'failed',
          error: msg.error,
          message: msg.error,
        });
      }
    };

    wsRef.current = new WSService({
      taskId,
      onMessage: (msg) => {
        switch (msg.type) {
          case 'progress':
            handleProgress(msg);
            break;
          case 'complete':
            handleComplete(msg);
            wsRef.current?.close();
            break;
          case 'error':
            handleError(msg);
            wsRef.current?.close();
            break;
        }
      },
    });

    return () => {
      wsRef.current?.close();
      wsRef.current = null;
    };
  }, [taskId, enabled]); // eslint-disable-line react-hooks/exhaustive-deps

  return {
    close: () => wsRef.current?.close(),
  };
}
