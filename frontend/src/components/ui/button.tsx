import { Loader2 } from 'lucide-react';
import { forwardRef, type ButtonHTMLAttributes } from 'react';
import { cn } from '@/lib/utils';

const VARIANTS = {
  primary: 'bg-primary text-primary-ink hover:opacity-90',
  secondary: 'border border-line bg-surface hover:bg-subtle',
  ghost: 'hover:bg-subtle',
};

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: keyof typeof VARIANTS;
  loading?: boolean;
}

export const buttonClass = (variant: keyof typeof VARIANTS = 'primary', className?: string) =>
  cn(
    'inline-flex h-10 items-center justify-center gap-2 whitespace-nowrap rounded-control px-4 text-sm font-medium transition duration-150 ease-out disabled:pointer-events-none disabled:opacity-50',
    VARIANTS[variant],
    className,
  );

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant, loading, className, children, disabled, type = 'button', ...props },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      className={buttonClass(variant, className)}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading && <Loader2 size={16} strokeWidth={1.5} className="animate-spin" aria-hidden />}
      {children}
    </button>
  );
});
