import type { HistoryEntry } from '@/hooks/useHistory';
import type { HistoryFilter } from '@/types/task';

interface HistoryFiltersProps {
  filter: HistoryFilter;
  onFilterChange: (filter: HistoryFilter) => void;
  total: number;
}

export default function HistoryFilters({ filter, onFilterChange, total }: HistoryFiltersProps) {
  return (
    <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 mb-4">
      {/* Search */}
      <div className="relative flex-1 max-w-sm">
        <svg
          className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-5.197-5.197m0 0A7.5 7.5 0 105.196 5.196a7.5 7.5 0 0010.607 10.607z" />
        </svg>
        <input
          type="text"
          placeholder="搜索文件名..."
          value={filter.search || ''}
          onChange={(e) => onFilterChange({ ...filter, search: e.target.value || undefined })}
          className="w-full pl-9 pr-3 py-2 text-sm border border-gray-200 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent placeholder-gray-400"
        />
      </div>

      {/* Status filter */}
      <div className="flex items-center gap-1.5">
        <button
          onClick={() => onFilterChange({ ...filter, status: undefined })}
          className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-colors ${
            !filter.status
              ? 'bg-primary-100 text-primary-700'
              : 'text-gray-500 hover:bg-gray-100'
          }`}
        >
          全部
        </button>
        <button
          onClick={() => onFilterChange({ ...filter, status: 'completed' })}
          className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-colors ${
            filter.status === 'completed'
              ? 'bg-green-100 text-green-700'
              : 'text-gray-500 hover:bg-gray-100'
          }`}
        >
          成功
        </button>
        <button
          onClick={() => onFilterChange({ ...filter, status: 'failed' })}
          className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-colors ${
            filter.status === 'failed'
              ? 'bg-red-100 text-red-700'
              : 'text-gray-500 hover:bg-gray-100'
          }`}
        >
          失败
        </button>
      </div>

      {/* Count */}
      <span className="text-xs text-gray-400 sm:ml-auto">
        共 {total} 条记录
      </span>
    </div>
  );
}
