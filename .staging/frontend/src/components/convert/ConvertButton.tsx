import { useUploadStore } from '@/stores/useUploadStore';
import Button from '@/components/common/Button';
import Spinner from '@/components/common/Spinner';
import { uploadAndConvert } from '@/services/convertService';
import { useAppStore } from '@/stores/useAppStore';
import { useConvertStore } from '@/stores/useConvertStore';
import { WSService } from '@/services/wsService';
import { isWSProgressMessage, isWSCompleteMessage, isWSErrorMessage } from '@/types/ws';

export default function ConvertButton() {
  const files = useUploadStore((s) => s.files);
  const setUploading = useUploadStore((s) => s.setUploading);
  const updateFileItem = useUploadStore((s) => s.updateFileItem);
  const isUploading = useUploadStore((s) => s.isUploading);
  const addToast = useAppStore((s) => s.addToast);
  const addActiveTask = useConvertStore((s) => s.addActiveTask);
  const updateTaskProgress = useConvertStore((s) => s.updateTaskProgress);
  const completeTask = useConvertStore((s) => s.completeTask);
  const failTask = useConvertStore((s) => s.failTask);

  const pendingFiles = files.filter((f) => f.status === 'pending');
  const hasActive = files.some(
    (f) => f.status === 'uploading' || f.status === 'converting'
  );

  const handleConvert = async () => {
    if (pendingFiles.length === 0) return;

    setUploading(true);
    let successCount = 0;
    let failCount = 0;

    for (const item of pendingFiles) {
      try {
        updateFileItem(item.id, {
          status: 'uploading',
          progress: 0,
          message: '上传中...',
        });

        const task = await uploadAndConvert(
          item.file,
          item.targetFormat,
          (event) => {
            if (event.total) {
              const pct = Math.round((event.loaded / event.total) * 100);
              updateFileItem(item.id, {
                status: 'uploading',
                progress: pct,
                message: `上传 ${pct}%`,
              });
            }
          }
        );

        updateFileItem(item.id, {
          status: 'uploaded',
          progress: 100,
          message: '文件已上传，开始转换...',
          taskId: task.id,
          pageCount: task.page_count,
        });

        // Add to convert store and start WS
        addActiveTask(task.id);

        new WSService({
          taskId: task.id,
          onMessage: (msg) => {
            if (isWSProgressMessage(msg)) {
              updateTaskProgress(task.id, msg.progress, msg.stage, msg.message);
              updateFileItem(item.id, {
                status: 'converting',
                progress: msg.progress,
                stage: msg.stage,
                message: msg.message,
              });
            } else if (isWSCompleteMessage(msg)) {
              completeTask(task.id, msg.output_filename);
              updateFileItem(item.id, {
                status: 'completed',
                progress: 100,
                stage: 'generating',
                message: '转换完成！',
                outputFilename: msg.output_filename,
              });
              successCount++;
            } else if (isWSErrorMessage(msg)) {
              failTask(task.id, msg.error);
              updateFileItem(item.id, {
                status: 'failed',
                error: msg.error,
                message: msg.error,
              });
              failCount++;
            }
          },
          onError: () => {
            failTask(task.id, '连接中断');
            updateFileItem(item.id, {
              status: 'failed',
              error: 'WebSocket 连接中断',
            });
            failCount++;
          },
        });

      } catch (err: any) {
        failCount++;
        const message = err?.message || '上传失败';
        updateFileItem(item.id, {
          status: 'failed',
          error: message,
          message: '上传失败',
        });
      }
    }

    setUploading(false);

    if (successCount > 0) {
      addToast({ type: 'success', message: `${successCount} 个文件已开始转换` });
    }
    if (failCount > 0) {
      addToast({ type: 'error', message: `${failCount} 个文件处理失败` });
    }
  };

  const isDisabled = pendingFiles.length === 0 || hasActive || isUploading;

  return (
    <div className="mt-6 flex justify-center">
      <Button
        variant="primary"
        size="lg"
        onClick={handleConvert}
        disabled={isDisabled}
        loading={isUploading}
        icon={
          !isUploading ? (
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182" />
            </svg>
          ) : undefined
        }
        className="px-8 shadow-lg hover:shadow-xl"
      >
        {isUploading
          ? '正在提交...'
          : hasActive
          ? '转换进行中...'
          : `开始转换 (${pendingFiles.length})`}
      </Button>
    </div>
  );
}
