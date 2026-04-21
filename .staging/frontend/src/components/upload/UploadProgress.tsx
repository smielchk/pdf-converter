interface UploadProgressProps {
  progress: number;
  label?: string;
}

export default function UploadProgress({ progress, label }: UploadProgressProps) {
  const pct = Math.min(Math.max(progress, 0), 100);

  return (
    <div className="w-full">
      {(label || true) && (
        <div className="flex justify-between items-center mb-0.5">
          {label && <span className="text-xs text-gray-500">{label}</span>}
          <span className="text-xs font-medium text-gray-600">{Math.round(pct)}%</span>
        </div>
      )}
      <div className="w-full bg-gray-100 rounded-full h-1.5 overflow-hidden">
        <div
          className="h-full bg-gradient-to-r from-primary-500 to-accent-500 rounded-full transition-all duration-300 ease-out"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
