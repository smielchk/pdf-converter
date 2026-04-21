import { useUploadStore } from '@/stores/useUploadStore';
import { useConvertStore } from '@/stores/useConvertStore';
import { useAppStore } from '@/stores/useAppStore';
import Button from '@/components/common/Button';
import { getDownloadUrl, getBatchDownloadUrl } from '@/services/convertService';
import { saveAs } from 'file-saver';

export default function ResultPanel() {
  const files = useUploadStore((s) => s.files);
  const clearFiles = useUploadStore((s) => s.clearFiles);
  const clearAll = useConvertStore((s) => s.clearAll);
  const openPreview = useAppStore((s) => s.openPreview);
  const addToast = useAppStore((s) => s.addToast);

  const completedFiles = files.filter((f) => f.status === 'completed');
  const failedFiles = files.filter((f) => f.status === 'failed');

  if (completedFiles.length === 0 && failedFiles.length === 0) return null;

  const handleDownload = async (item: typeof files[0]) => {
    if (!item.taskId) return;
    try {
      const url = getDownloadUrl(item.taskId);
      saveAs(url, item.outputFilename || `${item.name}.${item.targetFormat}`);
    } catch {
      addToast({ type: 'error', message: '下载失败，请重试' });
    }
  };

  const handleBatchDownload = async () => {
    const taskIds = completedFiles
      .map((f) => f.taskId)
      .filter((id): id is string => !!id);
    if (taskIds.length === 0) return;
    try {
      const url = getBatchDownloadUrl(taskIds);
      saveAs(url, 'conversions.zip');
    } catch {
      addToast({ type: 'error', message: '批量下载失败，请重试' });
    }
  };

  const handleClearAll = () => {
    clearFiles();
    clearAll();
  };

  return (
    <div className="mt-6 animate-[fadeIn_0.3s_ease-out]">
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-sm font-semibold text-gray-700">
          转换结果
          <span className="ml-1.5 text-xs font-normal text-gray-400">
            {completedFiles.length} 成功
            {failedFiles.length > 0 && ` / ${failedFiles.length} 失败`}
          </span>
        </h2>

        <div className="flex items-center gap-2">
          {completedFiles.length > 1 && (
            <Button variant="secondary" size="sm" onClick={handleBatchDownload}>
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M20.25 7.5l-.625 10.632a2.25 2.25 0 01-2.247 2.118H6.622a2.25 2.25 0 01-2.247-2.118L3.75 7.5m8.25 3v6.75m0 0l-3-3m3 3l3-3M3.375 7.5h17.25c.621 0 1.125-.504 1.125-1.125v-1.5c0-.621-.504-1.125-1.125-1.125H3.375c-.621 0-1.125.504-1.125 1.125v1.5c0 .621.504 1.125 1.125 1.125z" />
              </svg>
              打包下载
            </Button>
          )}
          <Button variant="ghost" size="sm" onClick={handleClearAll}>
            清除全部
          </Button>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100 overflow-hidden">
        {completedFiles.map((item) => (
          <div
            key={item.id}
            className="px-4 py-3 flex items-center gap-3 hover:bg-gray-50 transition-colors"
          >
            <div className="w-8 h-8 rounded-lg bg-green-100 flex items-center justify-center flex-shrink-0">
              <svg className="w-4 h-4 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 12.75l6 6 9-13.5" />
              </svg>
            </div>

            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-800 truncate">{item.name}</p>
              <p className="text-xs text-gray-400">
                {item.outputFilename || `转换为 ${item.targetFormat.toUpperCase()}`}
              </p>
            </div>

            <div className="flex items-center gap-1">
              <Button
                variant="primary"
                size="sm"
                onClick={() => handleDownload(item)}
                icon={
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3" />
                  </svg>
                }
              >
                下载
              </Button>
            </div>
          </div>
        ))}

        {failedFiles.map((item) => (
          <div
            key={item.id}
            className="px-4 py-3 flex items-center gap-3 bg-red-50/50"
          >
            <div className="w-8 h-8 rounded-lg bg-red-100 flex items-center justify-center flex-shrink-0">
              <svg className="w-4 h-4 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
              </svg>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-800 truncate">{item.name}</p>
              <p className="text-xs text-red-500 truncate">{item.error || '转换失败'}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
