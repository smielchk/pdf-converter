import { useState, useEffect, useMemo, useCallback } from 'react';
import { useHistory, type HistoryEntry } from '@/hooks/useHistory';
import { getTaskList, deleteTask } from '@/services/taskService';
import { useAppStore } from '@/stores/useAppStore';
import type { HistoryFilter } from '@/types/task';
import HistoryFilters from '@/components/history/HistoryFilters';
import HistoryList from '@/components/history/HistoryList';
import Button from '@/components/common/Button';

export default function HistoryPage() {
  const { load: loadLocal, remove: removeLocal, clear: clearLocal } = useHistory();
  const addToast = useAppStore((s) => s.addToast);

  const [items, setItems] = useState<HistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<HistoryFilter>({});
  const [hasMore, setHasMore] = useState(false);
  const [offset, setOffset] = useState(0);
  const limit = 20;

  // Load history from localStorage + server
  const fetchHistory = useCallback(async () => {
    setLoading(true);
    try {
      // Try server first
      const response = await getTaskList({ limit: 100, offset: 0 });
      const serverItems: HistoryEntry[] = response.tasks
        .filter((t) => t.status === 'completed' || t.status === 'failed')
        .map((t) => ({
          id: t.id,
          taskId: t.id,
          originalFilename: t.original_filename,
          outputFilename: t.output_filename,
          targetFormat: t.target_format as 'docx' | 'pptx',
          status: t.status as 'completed' | 'failed',
          fileSize: t.file_size,
          pageCount: t.page_count,
          errorMessage: t.error_message,
          downloadUrl: t.download_url ? `/api/v1${t.download_url}` : null,
          createdAt: t.created_at,
        }));

      if (serverItems.length > 0) {
        setItems(serverItems);
        setHasMore(serverItems.length < response.total);
      } else {
        // Fallback to localStorage
        setItems(loadLocal());
        setHasMore(false);
      }
    } catch {
      // Server unavailable — use localStorage
      setItems(loadLocal());
      setHasMore(false);
    } finally {
      setLoading(false);
    }
  }, [loadLocal]);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  // Filter items
  const filteredItems = useMemo(() => {
    return items.filter((item) => {
      if (filter.status && item.status !== filter.status) return false;
      if (filter.search) {
        const query = filter.search.toLowerCase();
        if (!item.originalFilename.toLowerCase().includes(query)) return false;
      }
      return true;
    });
  }, [items, filter]);

  const handleDelete = async (id: string) => {
    try {
      await deleteTask(id);
    } catch {
      // Ignore server errors for delete
    }
    removeLocal(id);
    setItems((prev) => prev.filter((i) => i.id !== id && i.taskId !== id));
    addToast({ type: 'success', message: '记录已删除' });
  };

  const handleClearAll = () => {
    clearLocal();
    setItems([]);
    addToast({ type: 'info', message: '历史记录已清除' });
  };

  const loadMore = async () => {
    try {
      const newOffset = offset + limit;
      const response = await getTaskList({ limit, offset: newOffset, status: filter.status });
      const newItems: HistoryEntry[] = response.tasks
        .filter((t) => t.status === 'completed' || t.status === 'failed')
        .map((t) => ({
          id: t.id,
          taskId: t.id,
          originalFilename: t.original_filename,
          outputFilename: t.output_filename,
          targetFormat: t.target_format as 'docx' | 'pptx',
          status: t.status as 'completed' | 'failed',
          fileSize: t.file_size,
          pageCount: t.page_count,
          errorMessage: t.error_message,
          downloadUrl: t.download_url ? `/api/v1${t.download_url}` : null,
          createdAt: t.created_at,
        }));
      setItems((prev) => [...prev, ...newItems]);
      setOffset(newOffset);
      setHasMore(items.length + newItems.length < response.total);
    } catch {
      addToast({ type: 'error', message: '加载更多失败' });
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8 sm:py-12">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">转换历史</h1>
          <p className="text-sm text-gray-500 mt-1">查看和管理你的转换记录</p>
        </div>
        {items.length > 0 && (
          <Button variant="ghost" size="sm" onClick={handleClearAll}>
            清除全部
          </Button>
        )}
      </div>

      {/* Filters */}
      <HistoryFilters
        filter={filter}
        onFilterChange={setFilter}
        total={filteredItems.length}
      />

      {/* List */}
      <HistoryList
        items={filteredItems}
        loading={loading}
        onDelete={handleDelete}
      />

      {/* Load more */}
      {hasMore && (
        <div className="mt-6 text-center">
          <Button variant="outline" size="sm" onClick={loadMore}>
            加载更多
          </Button>
        </div>
      )}
    </div>
  );
}
