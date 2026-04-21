import DropZone from '@/components/upload/DropZone';
import FileList from '@/components/upload/FileList';
import ConvertButton from '@/components/convert/ConvertButton';
import ProgressPanel from '@/components/convert/ProgressPanel';
import ResultPanel from '@/components/convert/ResultPanel';
import PreviewModal from '@/components/preview/PreviewModal';
import { useUploadStore } from '@/stores/useUploadStore';
import { useConvertStore } from '@/stores/useConvertStore';

export default function HomePage() {
  const files = useUploadStore((s) => s.files);
  const activeTasks = useConvertStore((s) => s.activeTasks);
  const hasActiveFiles = files.length > 0;
  const hasConverting = files.some(
    (f) => f.status === 'uploading' || f.status === 'converting'
  );

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-8 sm:py-12">
      {/* Hero */}
      <div className="text-center mb-8">
        <h1 className="text-3xl sm:text-4xl font-bold text-gray-900 mb-3">
          PDF 格式转换
        </h1>
        <p className="text-gray-500 text-base sm:text-lg max-w-xl mx-auto">
          将 PDF 文件快速转换为 Word 或 PowerPoint 格式，安全高效，无需安装软件。
        </p>
      </div>

      {/* Upload area */}
      <DropZone disabled={hasConverting} />

      {/* File list */}
      <FileList />

      {/* Convert button */}
      {hasActiveFiles && <ConvertButton />}

      {/* Progress panel */}
      <ProgressPanel />

      {/* Result panel */}
      <ResultPanel />

      {/* Preview modal */}
      <PreviewModal />

      {/* Features */}
      {!hasActiveFiles && activeTasks.size === 0 && (
        <div className="mt-16 grid grid-cols-1 sm:grid-cols-3 gap-6">
          {[
            {
              icon: (
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M16.5 10.5V6.75a4.5 4.5 0 10-9 0v3.75m-.75 11.25h10.5a2.25 2.25 0 002.25-2.25v-6.75a2.25 2.25 0 00-2.25-2.25H6.75a2.25 2.25 0 00-2.25 2.25v6.75a2.25 2.25 0 002.25 2.25z" />
                </svg>
              ),
              title: '安全可靠',
              desc: '文件在服务器端处理完成后自动清理，不会永久存储',
            },
            {
              icon: (
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M3.75 13.5l10.5-11.25L12 10.5h8.25L9.75 21.75 12 13.5H3.75z" />
                </svg>
              ),
              title: '快速转换',
              desc: '支持批量上传，实时查看转换进度，几分钟内完成',
            },
            {
              icon: (
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09zM18.259 8.715L18 9.75l-.259-1.035a3.375 3.375 0 00-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 002.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 002.455 2.456L21.75 6l-1.036.259a3.375 3.375 0 00-2.455 2.456z" />
                </svg>
              ),
              title: '高质量输出',
              desc: '保持原始排版，精确还原文档结构和格式',
            },
          ].map((feature) => (
            <div
              key={feature.title}
              className="text-center p-6 rounded-xl bg-white border border-gray-200"
            >
              <div className="w-12 h-12 mx-auto mb-3 rounded-xl bg-primary-50 text-primary-600 flex items-center justify-center">
                {feature.icon}
              </div>
              <h3 className="text-sm font-semibold text-gray-800 mb-1">{feature.title}</h3>
              <p className="text-xs text-gray-500">{feature.desc}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
