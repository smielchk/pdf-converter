import { useAppStore } from '@/stores/useAppStore';
import type { TargetFormat } from '@/types/task';

interface FormatSelectorProps {
  value: TargetFormat;
  onChange: (format: TargetFormat) => void;
  options?: TargetFormat[];
  size?: 'sm' | 'md';
  disabled?: boolean;
}

const formatLabels: Record<TargetFormat, { label: string; color: string }> = {
  docx: { label: 'Word', color: 'bg-blue-100 text-blue-700 border-blue-300' },
  pptx: { label: 'PPT', color: 'bg-orange-100 text-orange-700 border-orange-300' },
};

export default function FormatSelector({
  value,
  onChange,
  options,
  size = 'md',
  disabled = false,
}: FormatSelectorProps) {
  const supportedFormats = useAppStore((s) => s.supportedFormats);
  const formats = (options ?? supportedFormats) as TargetFormat[];

  return (
    <div className="flex rounded-lg overflow-hidden border border-gray-200">
      {formats.map((format) => {
        const { label, color } = formatLabels[format];
        const isActive = value === format;

        return (
          <button
            key={format}
            onClick={() => onChange(format)}
            disabled={disabled}
            className={`
              ${size === 'sm' ? 'px-2 py-1 text-xs' : 'px-3 py-1.5 text-xs'}
              font-medium transition-all duration-200 border-r last:border-r-0
              ${
                isActive
                  ? `${color} border-current`
                  : 'bg-white text-gray-500 hover:bg-gray-50 border-gray-200'
              }
              ${disabled ? 'cursor-not-allowed opacity-50' : 'cursor-pointer'}
            `}
          >
            {label}
          </button>
        );
      })}
    </div>
  );
}
