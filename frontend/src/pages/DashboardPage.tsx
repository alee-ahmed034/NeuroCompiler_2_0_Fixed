import React from 'react';
import { HealthStatusCard } from '../features/health/HealthStatusCard';
import type { UseHealthCheckResult } from '../hooks/useHealthCheck';
import {
  Code,
  Sparkles,
  GitBranch,
  SplitSquareVertical,
  Check,
  ChevronRight
} from 'lucide-react';

interface DashboardPageProps {
  health: UseHealthCheckResult;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({ health }) => {
  return (
    <div className="space-y-8">
      {/* Hero / Introduction */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-b from-indigo-950/40 via-slate-900 to-slate-900 border border-indigo-900/40 p-8 sm:p-10 shadow-2xl">
        <div className="relative z-10 max-w-3xl space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium bg-indigo-500/10 text-indigo-300 border border-indigo-500/30">
            <span className="w-1.5 h-1.5 rounded-full bg-indigo-400" />
            University Compiler Construction Project
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight leading-tight">
            NeuroCompiler <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-400 via-purple-300 to-pink-400">Studio</span>
          </h1>
          <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
            An AI-powered educational compiler and error-analysis studio designed for beginner programmers.
            Combining traditional formal compilation stages with plain-language AI diagnostic explanations,
            dynamic AST visualization, and diagnostic comparison.
          </p>
        </div>

        {/* Subtle background glow */}
        <div className="absolute -top-24 -right-24 w-96 h-96 bg-indigo-600/10 rounded-full blur-3xl pointer-events-none" />
      </div>

      {/* Core Pillars */}
      <div>
        <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-4">
          Core Project Pillars
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 hover:border-slate-700 transition-colors">
            <div className="w-10 h-10 rounded-lg bg-indigo-500/10 text-indigo-400 flex items-center justify-center mb-3">
              <Code className="w-5 h-5" />
            </div>
            <h3 className="font-semibold text-slate-100 text-sm mb-1.5">1. Compiler Engine</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Full traditional pipeline for the C-like NeuroLang: Lexing, Parsing, AST generation, Semantic Analysis, and IR.
            </p>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 hover:border-slate-700 transition-colors">
            <div className="w-10 h-10 rounded-lg bg-purple-500/10 text-purple-400 flex items-center justify-center mb-3">
              <Sparkles className="w-5 h-5" />
            </div>
            <h3 className="font-semibold text-slate-100 text-sm mb-1.5">2. AI Diagnostic Studio</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Explains syntax &amp; semantic errors in plain beginner-friendly language, explains root causes, and proposes fixes.
            </p>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 hover:border-slate-700 transition-colors">
            <div className="w-10 h-10 rounded-lg bg-cyan-500/10 text-cyan-400 flex items-center justify-center mb-3">
              <GitBranch className="w-5 h-5" />
            </div>
            <h3 className="font-semibold text-slate-100 text-sm mb-1.5">3. Compiler Visualizer</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Interactive node-edge graph renderings of the AST and Control Flow Graph powered by React Flow.
            </p>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 hover:border-slate-700 transition-colors">
            <div className="w-10 h-10 rounded-lg bg-emerald-500/10 text-emerald-400 flex items-center justify-center mb-3">
              <SplitSquareVertical className="w-5 h-5" />
            </div>
            <h3 className="font-semibold text-slate-100 text-sm mb-1.5">4. Comparison Engine</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Direct side-by-side comparison between formal compiler diagnostics and conversational AI guidance.
            </p>
          </div>
        </div>
      </div>

      {/* Real-time Health & Subsystem Status */}
      <HealthStatusCard health={health} />

      {/* Project Status */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-6">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
          <ChevronRight className="w-4 h-4 text-indigo-400" />
          Project Status
        </h3>
        <div className="space-y-3">
          <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-emerald-500/30">
            <div className="flex items-center gap-3">
              <div className="w-6 h-6 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center text-xs">
                <Check className="w-3.5 h-3.5" />
              </div>
              <p className="text-sm font-medium text-slate-200">Compilation Pipeline</p>
            </div>
            <span className="text-xs font-semibold text-emerald-400 bg-emerald-500/10 px-2.5 py-1 rounded-full border border-emerald-500/30">
              Complete
            </span>
          </div>

          <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-indigo-500/30">
            <div className="flex items-center gap-3">
              <div className="w-6 h-6 rounded-full bg-indigo-500/20 text-indigo-400 flex items-center justify-center text-xs">
                <Check className="w-3.5 h-3.5" />
              </div>
              <p className="text-sm font-medium text-slate-200">AI Debugging</p>
            </div>
            <span className="text-xs font-semibold text-indigo-400 bg-indigo-500/10 px-2.5 py-1 rounded-full border border-indigo-500/30">
              Active
            </span>
          </div>

          <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-indigo-500/30">
            <div className="flex items-center gap-3">
              <div className="w-6 h-6 rounded-full bg-indigo-500/20 text-indigo-400 flex items-center justify-center text-xs">
                <Check className="w-3.5 h-3.5" />
              </div>
              <p className="text-sm font-medium text-slate-200">GCC Comparison Lab</p>
            </div>
            <span className="text-xs font-semibold text-indigo-400 bg-indigo-500/10 px-2.5 py-1 rounded-full border border-indigo-500/30">
              Active
            </span>
          </div>

          <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-indigo-500/30">
            <div className="flex items-center gap-3">
              <div className="w-6 h-6 rounded-full bg-indigo-500/20 text-indigo-400 flex items-center justify-center text-xs">
                <Check className="w-3.5 h-3.5" />
              </div>
              <p className="text-sm font-medium text-slate-200">VM Debugger</p>
            </div>
            <span className="text-xs font-semibold text-indigo-400 bg-indigo-500/10 px-2.5 py-1 rounded-full border border-indigo-500/30">
              Active
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
