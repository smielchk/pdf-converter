const HISTORY_KEY = 'pdf-converter-history';
const MAX_ITEMS = 100;

export interface HistoryEntry {
  id: string;
  taskId: string;
  originalFilename: string;
  outputFilename: string | null;
  targetFormat: 'docx' | 'pptx';
  status: 'completed' | 'failed';
  fileSize: number;
  pageCount: number | null;
  errorMessage: string | null;
  downloadUrl: string | null;
  createdAt: string;
}

export function useHistory() {
  function load(): HistoryEntry[] {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      if (!raw) return [];
      return JSON.parse(raw) as HistoryEntry[];
    } catch {
      return [];
    }
  }

  function save(entries: HistoryEntry[]) {
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(entries.slice(0, MAX_ITEMS)));
    } catch {
      // localStorage full — silently fail
    }
  }

  function add(entry: Omit<HistoryEntry, 'id' | 'createdAt'>): HistoryEntry {
    const entries = load();
    const newItem: HistoryEntry = {
      ...entry,
      id: crypto.randomUUID(),
      createdAt: new Date().toISOString(),
    };
    entries.unshift(newItem);
    save(entries);
    return newItem;
  }

  function addBatch(items: Omit<HistoryEntry, 'id' | 'createdAt'>[]): HistoryEntry[] {
    const entries = load();
    const newItems: HistoryEntry[] = items.map((item) => ({
      ...item,
      id: crypto.randomUUID(),
      createdAt: new Date().toISOString(),
    }));
    entries.unshift(...newItems);
    save(entries);
    return newItems;
  }

  function remove(id: string) {
    const entries = load().filter((e) => e.id !== id);
    save(entries);
  }

  function clear() {
    localStorage.removeItem(HISTORY_KEY);
  }

  return { load, add, addBatch, remove, clear };
}
