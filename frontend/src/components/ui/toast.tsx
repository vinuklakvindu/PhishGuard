import * as Radix from '@radix-ui/react-toast';
import { createContext, useCallback, useContext, useState, type ReactNode } from 'react';

const ToastContext = createContext<(message: string) => void>(() => {});
export const useToast = () => useContext(ToastContext);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<{ id: number; message: string }[]>([]);
  const show = useCallback((message: string) => {
    setToasts((list) => [...list, { id: Date.now() + Math.random(), message }]);
  }, []);

  return (
    <ToastContext.Provider value={show}>
      <Radix.Provider duration={4000}>
        {children}
        {toasts.map((toast) => (
          <Radix.Root
            key={toast.id}
            className="card animate-reveal px-4 py-3 shadow-sm"
            onOpenChange={(open) => {
              if (!open) setToasts((list) => list.filter((t) => t.id !== toast.id));
            }}
          >
            <Radix.Title>{toast.message}</Radix.Title>
          </Radix.Root>
        ))}
        <Radix.Viewport className="fixed bottom-4 right-4 z-50 flex w-80 max-w-[calc(100%-32px)] flex-col gap-2" />
      </Radix.Provider>
    </ToastContext.Provider>
  );
}
