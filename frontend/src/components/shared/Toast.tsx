import { createContext, useContext, useState, useCallback } from "react";
import type { ReactNode } from "react";

interface ToastState {
  message: string;
  type: "success" | "error" | "info";
}

const ToastContext = createContext<((msg: string, type?: ToastState["type"]) => void) | null>(null);

export function useToast() {
  const ctx = useContext(ToastContext);
  return ctx ?? (() => {});
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<ToastState | null>(null);

  const show = useCallback((message: string, type: ToastState["type"] = "success") => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3000);
  }, []);

  return (
    <ToastContext.Provider value={show}>
      {children}
      {toast && (
        <div
          className={`fixed bottom-4 right-4 z-[100] rounded-lg px-4 py-3 shadow-lg ${
            toast.type === "success"
              ? "bg-emerald-600 text-white"
              : toast.type === "error"
                ? "bg-red-600 text-white"
                : "bg-slate-700 text-slate-200"
          }`}
        >
          {toast.message}
        </div>
      )}
    </ToastContext.Provider>
  );
}
