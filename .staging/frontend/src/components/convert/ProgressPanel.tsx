import { useUploadStore } from '@/stores/useUploadStore';
import TaskProgressItem from './TaskProgressItem';

export default function ProgressPanel() {
  const files = useUploadStore((s) => s.files);

  const activeFiles = files.filter(
    (f) => f.status === 'uploading' || f.status === 'converting'
  );

  if (activeFiles.length === 0) return null;

  return (
    <div className="mt-6 animate-[fadeIn_0.3s_ease-out]">
      <h2 className="text-sm font-semibold text-gray-700 mb-3">转换进度</h2>
      <div className="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100 overflow-hidden">
        {activeFiles.map((item) => (
          <TaskProgressItem key={item.id} item={item} />
        ))}
      </div>
    </div>
  );
}
