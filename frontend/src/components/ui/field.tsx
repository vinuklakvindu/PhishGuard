import { forwardRef, useId, type InputHTMLAttributes } from 'react';
import { cn } from '@/lib/utils';

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  hideLabel?: boolean;
}

export const Field = forwardRef<HTMLInputElement, FieldProps>(function Field(
  { label, error, hideLabel, className, ...props },
  ref,
) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className={cn('mb-2 block text-sm font-medium', hideLabel && 'sr-only')}>
        {label}
      </label>
      <input
        ref={ref}
        id={id}
        className={cn('field h-10', error && 'border-high', className)}
        aria-invalid={!!error}
        aria-describedby={error ? `${id}-error` : undefined}
        {...props}
      />
      {error && (
        <p id={`${id}-error`} role="alert" className="mt-2 text-sm">
          {error}
        </p>
      )}
    </div>
  );
});
