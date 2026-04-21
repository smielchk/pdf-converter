import { useUploadStore } from '@/stores/useUploadStore';
import { useAppStore } from '@/stores/useAppStore';
import FormatSelector from './FormatSelector';
import UploadProgress from './UploadProgress';
import type { FileItem } from '@/types/task';

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

const statusConfig: Record<string, { label: string; color: string; icon: React.ReactNode }> = {
  pending: {
    label: '等待中',
    color: 'text-gray-400',
    icon: (
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v6h4.5m4.5 0a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  },
  uploading: {
    label: '上传中',
    color: 'text-blue-500',
    icon: (
      <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
      </svg>
    ),
  },
  uploaded: {
    label: '已上传',
    color: 'text-green-500',
    icon: (
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 12.75l6 6 9-13.5" />
      </svg>
    ),
  },
  converting: {
    label: '转换中',
    color: 'text-primary-500',
    icon: (
      <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
      </svg>
    ),
  },
  completed: {
    label: '已完成',
    color: 'text-green-600',
    icon: (
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  },
  failed: {
    label: '失败',
    color: 'text-red-500',
    icon: (
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
      </svg>
    ),
  },
};

interface FileItemProps {
  item: FileItem;
}

export default function FileItem({ item }: FileItemProps) {
  const removeFile = useUploadStore((s) => s.removeFile);
  const setTargetFormat = useUploadStore((s) => s.setTargetFormat);
  const openPreview = useAppStore((s) => s.openPreview);

  const config = statusConfig[item.status] || statusConfig.pending;
  const canModify = item.status === 'pending';

  const handlePreview = () => {
    if (item.file) {
      openPreview({
        name: item.name,
        type: 'pdf',
        url: URL.createObjectURL(item.file),
      });
    }
  };

  return (
    <div className="group flex items-start gap-3 p-3 bg-white rounded-xl border border-gray-200 hover:border-gray-300 hover:shadow-sm transition-all">
      {/* PDF Icon */}
      <div className="flex-shrink-0 w-10 h-10 rounded-lg bg-red-50 flex items-center justify-center">
        <svg className="w-5 h-5 text-red-500" viewBox="0 0 24 24" fill="currentColor">
          <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8l-6-6zM6 20V4h7v5h5v11H6z" />
          <path d="M8 12h8v1.5H8V12zm0 3h6v1.5H8V15z" opacity="0.6" />
        </svg>
      </div>

      {/* Info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <p className="text-sm font-medium text-gray-800 truncate" title={item.name}>
            {item.name}
          </p>
          <span className={`flex-shrink-0 flex items-center gap-1 text-xs ${config.color}`}>
            {config.icon}
            {config.label}
          </span>
        </div>

        <div className="flex items-center gap-3 mt-0.5">
          <span className="text-xs text-gray-400">{formatFileSize(item.size)}</span>
          {item.pageCount && (
            <span className="text-xs text-gray-400">{item.pageCount} 页</span>
          )}
          {item.message && item.status !== 'pending' && (
            <span className="text-xs text-gray-500 truncate">{item.message}</span>
          )}
        </div>

        {/* Upload progress */}
        {item.status === 'uploading' && (
          <div className="mt-2">
            <UploadProgress progress={item.progress} />
          </div>
        )}

        {/* Convert progress */}
        {item.status === 'converting' && item.progress > 0 && (
          <div className="mt-2">
            <UploadProgress
              progress={item.progress}
              label={`${item.stage === 'parsing' ? '解析' : item.stage === 'converting' ? '转换' : '生成'}中...`}
            />
          </div>
        )}

        {/* Error */}
        {item.status === 'failed' && item.error && (
          <p className="text-xs text-red-500 mt-1">{item.error}</p>
        )}
      </div>

      {/* Actions */}
      <div className="flex-shrink-0 flex items-center gap-1.5">
        {/* Preview button */}
        {(item.status === 'pending' || item.status === 'uploaded') && (
          <button
            onClick={handlePreview}
            className="p-1.5 text-gray-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors"
            title="预览"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M2.036 12.322a1.012 1.012 0 010-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.963-7.178z" />
              <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
          </button>
        )}

        {/* Format selector */}
        {canModify && (
          <FormatSelector
            value={item.targetFormat}
            onChange={(format) => setTargetFormat(item.id, format)}
          />
        )}

        {/* Remove */}
        {canModify && (
          <button
            onClick={() => removeFile(item.id)}
            className="p-1.5 text-gray-300 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors opacity-0 group-hover:opacity-100"
            title="删除"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        )}
      </div>
    </div>
  );
}
