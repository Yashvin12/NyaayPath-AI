import React from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';

export class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error("ErrorBoundary caught an error:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-[#050505] flex items-center justify-center p-6 text-neutral-200 font-sans">
          <div className="max-w-md w-full bg-white/[0.02] border border-white/[0.07] rounded-[2rem] p-8 text-center shadow-[0_0_60px_rgba(0,0,0,0.4)]">
            <div className="w-16 h-16 mx-auto mb-6 bg-red-500/10 rounded-full flex items-center justify-center border border-red-500/20">
              <AlertCircle size={32} className="text-red-400" />
            </div>
            <h1 className="text-2xl font-bold text-white mb-3">Something went wrong</h1>
            <p className="text-neutral-400 text-sm mb-8 leading-relaxed">
              We encountered an unexpected error while loading this page. 
              {this.state.error && <span className="block mt-2 text-xs opacity-70">Details: {this.state.error.message}</span>}
            </p>
            <button
              onClick={() => window.location.reload()}
              className="inline-flex items-center gap-2 bg-orange-500 text-white px-6 py-3 rounded-full text-sm font-bold hover:bg-orange-400 transition-all shadow-[0_0_18px_rgba(249,115,22,0.25)]"
            >
              <RefreshCw size={16} /> Try Again
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;
