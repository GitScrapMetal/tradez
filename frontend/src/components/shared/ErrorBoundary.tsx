import { Component, type ReactNode } from "react";

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error?: Error;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  render() {
    if (this.state.hasError) {
      return (
        this.props.fallback ?? (
          <div className="flex min-h-[200px] flex-col items-center justify-center gap-4 p-8 text-center">
            <p className="text-lg font-medium text-red-600">Something went wrong</p>
            <p className="text-sm text-slate-600">{this.state.error?.message}</p>
          </div>
        )
      );
    }
    return this.props.children;
  }
}
