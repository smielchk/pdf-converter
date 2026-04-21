import { useUploadStore } from '@/stores/useUploadStore';
import FileItem from './FileItem';
import FormatSelector from './FormatSelector';
import { useAppStore } from '@/stores/useAppStore';
import type { TargetFormat } from '@/types/task';

export default function FileList() {
  const files = useUploadStore((s) => s.files);
  const setAllFormats = useUploadStore((s) => s.setAllFormats);
  const clearFiles = useUploadStore((s) => s.clearFiles);
  const isUploading = useUploadStore((s) => s.isUploading);
  const supportedFormats = useAppStore((s) => s.supportedFormats);

  if (files.length === 0) return null;

  const hasActiveTasks = files.some(
    (f) => f.status === 'uploading' || f.status === 'converting'
  );

  return (
    <div className="mt-6 animate-[fadeIn_0.3s_ease-out]">
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-3">
          <h2 className="text-sm font-semibold text-gray-700">
            已选择 {files.length} 个文件
          </h2>
          {files.length > 1 && !hasActiveTasks && (
            <FormatSelector
              value={files[0].targetFormat}
              onChange={(format) => setAllFormats(format)}
              options={supportedFormats as TargetFormat[]}
              size="sm"
            />
          )}
        </div>

        {!hasActiveTasks && (
          <button
            onClick={clearFiles}
            className="text-xs text-gray-400 hover:text-red-500 transition-colors flex items-center gap-1"
          >
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M14.74 9l-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 01-2.244 2.077H8.084a2.25 2.25 0 01-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 00-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 013.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 00-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 00-7.5 0" />
            </svg>
            清空全部
          </button>
        )}
      </div>

      {/* File items */}
      <div className="space-y-2">
        {files.map((item) => (
          <FileItem key={item.id} item={item} />
        ))}
      </div>
    </div>
  );
}
