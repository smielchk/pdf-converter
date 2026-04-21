import ProgressBar from '@/components/common/ProgressBar';
import type { FileItem } from '@/types/task';

const stageLabels: Record<string, string> = {
  parsing: '解析',
  converting: '转换',
  generating: '生成',
};

interface TaskProgressItemProps {
  item: FileItem;
}

export default function TaskProgressItem({ item }: TaskProgressItemProps) {
  const isActive = item.status === 'uploading' || item.status === 'converting';
  const variant = item.status === 'failed' ? 'danger' : 'primary';

  return (
    <div className="px-4 py-3">
      <div className="flex items-center justify-between mb-1.5">
        <div className="flex items-center gap-2 min-w-0">
          <div className={`w-2 h-2 rounded-full ${isActive ? 'bg-primary-500 animate-pulse' : 'bg-gray-300'}`} />
          <span className="text-sm text-gray-800 truncate">{item.name}</span>
          <span className="text-xs px-1.5 py-0.5 rounded bg-gray-100 text-gray-500 font-medium uppercase">
            {item.targetFormat}
          </span>
        </div>
        <span className="text-xs text-gray-500 flex-shrink-0 ml-2">
          {item.status === 'uploading'
            ? `上传 ${item.progress}%`
            : `${stageLabels[item.stage] || ''} ${item.progress}%`}
        </span>
      </div>

      <ProgressBar
        value={item.progress}
        size="sm"
        variant={variant}
        showPercent={false}
      />

      {item.message && (
        <p className="text-xs text-gray-500 mt-1">{item.message}</p>
      )}
    </div>
  );
}
