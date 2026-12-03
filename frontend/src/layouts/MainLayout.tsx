import React from 'react';
import { Cpu, Terminal, BookOpen, Layers } from 'lucide-react';
import { StatusBadge } from '../components/common/StatusBadge';
import { apiClient } from '../services/api';
import type { UseHealthCheckResult } from '../hooks/useHealthCheck';

interface MainLayoutProps {
  children: React.ReactNode;
  health: UseHealthCheckResult;
}

export const MainLayout: React.FC<MainLayoutProps> = ({ children, health }) => {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans selection:bg-indigo-500 selection:text-white">
      {/* Top Navigation Bar */}
      <header className="border-b border-slate-800 bg-slate-900/75 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 via-purple-600 to-pink-500 flex items-center justify-center shadow-lg shadow-indigo-500/20">
              <Cpu className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-bold text-lg text-white tracking-tight">NeuroCompiler</span>
                <span className="text-[10px] font-semibold bg-indigo-500/20 text-indigo-400 px-2 py-0.5 rounded-full border border-indigo-500/30">
                  Foundation
                </span>
              </div>
              <p className="text-xs text-slate-400">AI-Powered Educational Compiler Studio</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden sm:flex items-center gap-2 bg-slate-950/70 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-400">
              <Terminal className="w-3.5 h-3.5 text-slate-400" />
              <span>FastAPI Backend:</span>
              <StatusBadge
                status={
                  health.state === 'success'
                    ? 'Online'
                    : health.state === 'loading'
                    ? 'Connecting'
                    : 'Offline'
                }
                variant={
                  health.state === 'success'
                    ? 'success'
                    : health.state === 'loading'
                    ? 'warning'
                    : 'error'
                }
                pulse={health.state === 'success' || health.state === 'loading'}
              />
            </div>

            <a
              href={`${apiClient.getBaseUrl()}/docs`}
              target="_blank"
              rel="noreferrer"
              className="hidden md:inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-slate-300 hover:text-white bg-slate-800 hover:bg-slate-700 rounded-lg border border-slate-700 transition-colors"
            >
              <BookOpen className="w-3.5 h-3.5" />
              API Docs
            </a>
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {children}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-slate-900/40 py-6 text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Layers className="w-4 h-4 text-indigo-400" />
            <span>Compiler Construction University Project &bull; NeuroCompiler System</span>
          </div>
          <div>
            <span>AI-Powered Compiler &bull; Full Stack</span>
          </div>
        </div>
      </footer>
    </div>
  );
};
