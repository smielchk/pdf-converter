import type { HistoryEntry } from '@/hooks/useHistory';
import HistoryItem from './HistoryItem';
import Spinner from '@/components/common/Spinner';

interface HistoryListProps {
  items: HistoryEntry[];
  loading?: boolean;
  onDelete: (id: string) => void;
}

export default function HistoryList({ items, loading, onDelete }: HistoryListProps) {
  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Spinner size="lg" />
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-center">
        <div className="w-16 h-16 mb-4 rounded-2xl bg-gray-100 flex items-center justify-center">
          <svg className="w-8 h-8 text-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v6h4.5m4.5 0a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </div>
        <h3 className="text-base font-medium text-gray-500 mb-1">暂无转换记录</h3>
        <p className="text-sm text-gray-400">转换完成的文件将在这里显示</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {items.map((item) => (
        <HistoryItem key={item.id} item={item} onDelete={onDelete} />
      ))}
    </div>
  );
}
