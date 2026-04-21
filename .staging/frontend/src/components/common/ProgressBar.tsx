import { useEffect, useState } from 'react';

interface ProgressBarProps {
  value: number; // 0-100
  max?: number;
  label?: string;
  showPercent?: boolean;
  size?: 'sm' | 'md' | 'lg';
  variant?: 'primary' | 'accent' | 'success' | 'warning' | 'danger';
  animated?: boolean;
  className?: string;
}

const variantClasses: Record<string, string> = {
  primary: 'bg-primary-500',
  accent: 'bg-accent-500',
  success: 'bg-green-500',
  warning: 'bg-amber-500',
  danger: 'bg-red-500',
};

const sizeClasses: Record<string, string> = {
  sm: 'h-1.5',
  md: 'h-2.5',
  lg: 'h-4',
};

export default function ProgressBar({
  value,
  max = 100,
  label,
  showPercent = true,
  size = 'md',
  variant = 'primary',
  animated = true,
  className = '',
}: ProgressBarProps) {
  const [displayValue, setDisplayValue] = useState(0);
  const percentage = Math.min(Math.max((value / max) * 100, 0), 100);

  useEffect(() => {
    if (!animated) {
      setDisplayValue(percentage);
      return;
    }

    // Animate toward target
    const timer = setTimeout(() => setDisplayValue(percentage), 50);
    return () => clearTimeout(timer);
  }, [percentage, animated]);

  return (
    <div className={className}>
      {(label || showPercent) && (
        <div className="flex justify-between items-center mb-1">
          {label && (
            <span className="text-sm text-gray-600">{label}</span>
          )}
          {showPercent && (
            <span className="text-sm font-medium text-gray-700">
              {Math.round(displayValue)}%
            </span>
          )}
        </div>
      )}
      <div
        className={`w-full bg-gray-200 rounded-full overflow-hidden ${sizeClasses[size]}`}
        role="progressbar"
        aria-valuenow={value}
        aria-valuemin={0}
        aria-valuemax={max}
      >
        <div
          className={`${variantClasses[variant]} rounded-full transition-all duration-500 ease-out ${
            size === 'lg' ? 'h-full' : 'h-full'
          }`}
          style={{ width: `${displayValue}%` }}
        />
      </div>
    </div>
  );
}
