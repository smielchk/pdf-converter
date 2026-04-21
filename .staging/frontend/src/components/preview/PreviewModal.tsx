import { useEffect } from 'react';
import { useAppStore } from '@/stores/useAppStore';

interface PreviewModalProps {
  isOpen: boolean;
  onClose?: () => void;
}

export default function PreviewModal({ isOpen, onClose }: PreviewModalProps) {
  const isPreviewOpen = useAppStore((s) => s.isPreviewOpen);
  const previewFile = useAppStore((s) => s.previewFile);
  const closePreview = useAppStore((s) => s.closePreview);

  const open = isOpen ?? isPreviewOpen;
  const file = previewFile;

  const handleClose = () => {
    closePreview();
    onClose?.();
  };

  // Escape key handler
  useEffect(() => {
    if (!open) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') handleClose();
    };
    document.addEventListener('keydown', handleKey);
    return () => document.removeEventListener('keydown', handleKey);
  }, [open]); // eslint-disable-line react-hooks/exhaustive-deps

  // Lock body scroll
  useEffect(() => {
    if (open) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = '';
    }
    return () => {
      document.body.style.overflow = '';
    };
  }, [open]);

  if (!open || !file) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={handleClose}
      />

      {/* Modal */}
      <div className="relative w-full max-w-5xl h-[85vh] mx-4 bg-white rounded-2xl shadow-2xl flex flex-col overflow-hidden animate-[fadeIn_0.2s_ease-out]">
        {/* Header */}
        <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 flex-shrink-0">
          <div className="flex items-center gap-2 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-red-100 flex items-center justify-center flex-shrink-0">
              <svg className="w-4 h-4 text-red-500" viewBox="0 0 24 24" fill="currentColor">
                <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8l-6-6z" />
              </svg>
            </div>
            <span className="text-sm font-medium text-gray-700 truncate">{file.name}</span>
          </div>

          <div className="flex items-center gap-1">
            <button
              onClick={handleClose}
              className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
              title="关闭"
            >
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-hidden">
          {file.type === 'pdf' && file.url && (
            <iframe
              src={file.url}
              className="w-full h-full"
              title={file.name}
            />
          )}

          {file.type === 'docx' && (
            <div className="flex items-center justify-center h-full text-gray-400">
              <div className="text-center">
                <div className="w-16 h-16 mx-auto mb-3 rounded-2xl bg-blue-50 flex items-center justify-center">
                  <svg className="w-8 h-8 text-blue-400" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8l-6-6zM6 20V4h7v5h5v11H6z" />
                    <text x="8" y="18" fontSize="7" fill="currentColor" fontWeight="bold">W</text>
                  </svg>
                </div>
                <p className="text-sm">Word 文档预览</p>
                <p className="text-xs mt-1">转换完成后可下载查看</p>
              </div>
            </div>
          )}

          {file.type === 'pptx' && (
            <div className="flex items-center justify-center h-full text-gray-400">
              <div className="text-center">
                <div className="w-16 h-16 mx-auto mb-3 rounded-2xl bg-orange-50 flex items-center justify-center">
                  <svg className="w-8 h-8 text-orange-400" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8l-6-6zM6 20V4h7v5h5v11H6z" />
                    <text x="7" y="18" fontSize="7" fill="currentColor" fontWeight="bold">P</text>
                  </svg>
                </div>
                <p className="text-sm">PPT 演示预览</p>
                <p className="text-xs mt-1">转换完成后可下载查看</p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
