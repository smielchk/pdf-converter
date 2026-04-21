import { useAppStore } from '@/stores/useAppStore';
import type { Toast as ToastType } from '@/stores/useAppStore';

const iconMap: Record<ToastType['type'], { bg: string; icon: string; ariaLabel: string }> = {
  success: { bg: 'bg-green-100 text-green-600', icon: '✓', ariaLabel: 'Success' },
  error: { bg: 'bg-red-100 text-red-600', icon: '✕', ariaLabel: 'Error' },
  warning: { bg: 'bg-amber-100 text-amber-600', icon: '⚠', ariaLabel: 'Warning' },
  info: { bg: 'bg-blue-100 text-blue-600', icon: 'i', ariaLabel: 'Info' },
};

const borderMap: Record<ToastType['type'], string> = {
  success: 'border-l-green-500',
  error: 'border-l-red-500',
  warning: 'border-l-amber-500',
  info: 'border-l-blue-500',
};

function ToastItem({ toast }: { toast: ToastType }) {
  const removeToast = useAppStore((s) => s.removeToast);
  const { bg, icon, ariaLabel } = iconMap[toast.type];

  return (
    <div
      className={`
        flex items-start gap-3 px-4 py-3 rounded-lg shadow-lg border-l-4
        bg-white max-w-sm w-full
        animate-[slideIn_0.3s_ease-out]
        ${borderMap[toast.type]}
      `}
      role="alert"
    >
      <span
        className={`flex-shrink-0 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${bg}`}
        aria-label={ariaLabel}
      >
        {icon}
      </span>
      <p className="flex-1 text-sm text-gray-700 leading-snug">{toast.message}</p>
      <button
        onClick={() => removeToast(toast.id)}
        className="flex-shrink-0 text-gray-400 hover:text-gray-600 transition-colors"
        aria-label="Dismiss"
      >
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </button>
    </div>
  );
}

export default function Toast() {
  const toasts = useAppStore((s) => s.toasts);

  if (toasts.length === 0) return null;

  return (
    <div className="fixed top-4 right-4 z-50 flex flex-col gap-2">
      {toasts.map((toast) => (
        <ToastItem key={toast.id} toast={toast} />
      ))}
    </div>
  );
}
