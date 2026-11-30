import React, { useState, useEffect } from 'react';
import {
  Activity,
  CheckCircle2,
  AlertTriangle,
  Sparkles,
  TrendingUp,
  Terminal,
  Code2,
  RefreshCw,
  Loader2,
  ArrowRight,
  ShieldCheck,
} from 'lucide-react';
import { useStudio } from '../../context/StudioContext';
import { compilerService } from '../../services/compiler';
import type { DashboardStats, CompilationSessionItem, AIDebugSessionItem } from '../../types/compiler';

export const DashboardPage: React.FC = () => {
  const { setActivePage, setCode } = useStudio();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchStats = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await compilerService.getDashboardStats();
      setStats(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to fetch dashboard metrics');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const handleOpenSourceInEditor = (source: string) => {
    setCode(source);
    setActivePage('studio');
  };

  return (
    <div className="h-full flex flex-col p-6 space-y-6 overflow-y-auto">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-5 rounded-2xl bg-gradient-to-r from-slate-900 via-indigo-950/40 to-slate-900 border border-slate-800 shadow-xl shrink-0">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              <Activity className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-white tracking-tight">
                NeuroCompiler Platform Analytics
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Real database metrics across compilation runs, AI error explanations, and verified fixes.
              </p>
            </div>
          </div>
        </div>

        <button
          onClick={fetchStats}
          disabled={isLoading}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold text-slate-300 bg-slate-800/80 hover:bg-slate-800 border border-slate-700/80 cursor-pointer disabled:opacity-50 transition-colors shrink-0"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          <span>Refresh Analytics</span>
        </button>
      </div>

      {/* Loading & Error States */}
      {isLoading && !stats && (
        <div className="flex-1 flex flex-col items-center justify-center py-20 gap-3">
          <Loader2 className="w-8 h-8 text-indigo-400 animate-spin" />
          <p className="text-xs text-slate-400">Loading metrics from persistent database...</p>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-xs text-rose-300 flex items-center gap-2.5">
          <AlertTriangle className="w-4 h-4 shrink-0 text-rose-400" />
          <span>{error}</span>
        </div>
      )}

      {/* Aggregate Metric Cards */}
      {stats && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Total Compilations */}
          <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 shadow-sm flex items-start justify-between">
            <div>
              <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                Total Compilations
              </span>
              <div className="text-2xl font-bold text-white font-mono mt-1">
                {stats.total_compilations}
              </div>
              <div className="flex items-center gap-1.5 mt-2 text-[11px] text-emerald-400">
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>{stats.successful_compilations} successful</span>
              </div>
            </div>
            <div className="p-2.5 rounded-xl bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              <Terminal className="w-5 h-5" />
            </div>
          </div>

          {/* Compilation Success Rate */}
          <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 shadow-sm flex items-start justify-between">
            <div>
              <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                Success Rate
              </span>
              <div className="text-2xl font-bold text-indigo-300 font-mono mt-1">
                {stats.success_rate_percent}%
              </div>
              <div className="flex items-center gap-1.5 mt-2 text-[11px] text-rose-400">
                <AlertTriangle className="w-3.5 h-3.5" />
                <span>{stats.failed_compilations} compilation errors</span>
              </div>
            </div>
            <div className="p-2.5 rounded-xl bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              <TrendingUp className="w-5 h-5" />
            </div>
          </div>

          {/* AI Debug Sessions */}
          <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 shadow-sm flex items-start justify-between">
            <div>
              <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                AI Debug Sessions
              </span>
              <div className="text-2xl font-bold text-purple-300 font-mono mt-1">
                {stats.total_ai_sessions}
              </div>
              <div className="flex items-center gap-1.5 mt-2 text-[11px] text-purple-400">
                <Sparkles className="w-3.5 h-3.5" />
                <span>Grounded Gemini explanations</span>
              </div>
            </div>
            <div className="p-2.5 rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20">
              <Sparkles className="w-5 h-5" />
            </div>
          </div>

          {/* Verified Fixes */}
          <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 shadow-sm flex items-start justify-between">
            <div>
              <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                Verified Corrections
              </span>
              <div className="text-2xl font-bold text-emerald-400 font-mono mt-1">
                {stats.verified_fixes}
              </div>
              <div className="flex items-center gap-1.5 mt-2 text-[11px] text-emerald-300">
                <ShieldCheck className="w-3.5 h-3.5" />
                <span>{stats.fix_acceptance_rate_percent}% fix approval rate</span>
              </div>
            </div>
            <div className="p-2.5 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <CheckCircle2 className="w-5 h-5" />
            </div>
          </div>
        </div>
      )}

      {/* Main Split Panels */}
      {stats && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Recent Compilations */}
          <div className="p-5 rounded-2xl bg-slate-900/80 border border-slate-800 flex flex-col space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Code2 className="w-4 h-4 text-indigo-400" />
                <h3 className="text-sm font-semibold text-white">Recent Compilation Runs</h3>
              </div>
              <button
                onClick={() => setActivePage('studio')}
                className="text-xs text-indigo-400 hover:text-indigo-300 cursor-pointer flex items-center gap-1"
              >
                <span>Open Studio</span>
                <ArrowRight className="w-3 h-3" />
              </button>
            </div>

            {stats.recent_compilations.length === 0 ? (
              <p className="text-xs text-slate-500 italic py-6 text-center">
                No compilation sessions recorded yet. Run a program in Compiler Studio!
              </p>
            ) : (
              <div className="space-y-2.5">
                {stats.recent_compilations.map((c: CompilationSessionItem) => (
                  <div
                    key={c.id}
                    className="p-3 rounded-xl bg-slate-950/60 border border-slate-800/80 flex items-center justify-between gap-3 text-xs"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                            c.compilation_success
                              ? 'bg-emerald-500/20 text-emerald-300'
                              : 'bg-rose-500/20 text-rose-300'
                          }`}
                        >
                          {c.compilation_success ? 'Success' : 'Error'}
                        </span>
                        <span className="text-[10px] text-slate-500 font-mono">
                          {c.optimization_level} · {c.execution_time_ms}ms · {c.step_count} steps
                        </span>
                      </div>
                      <p className="text-[11px] font-mono text-slate-300 truncate">
                        {c.source_code.split('\n')[0] || 'Source Code'}
                      </p>
                    </div>

                    <button
                      onClick={() => handleOpenSourceInEditor(c.source_code)}
                      className="px-2.5 py-1 rounded-lg text-[11px] font-medium text-slate-300 hover:text-white bg-slate-800 hover:bg-slate-700 cursor-pointer transition-colors shrink-0"
                    >
                      Load Code
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Recent AI Debugging Sessions */}
          <div className="p-5 rounded-2xl bg-slate-900/80 border border-slate-800 flex flex-col space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-purple-400" />
                <h3 className="text-sm font-semibold text-white">AI Fix & Explanation History</h3>
              </div>
              <button
                onClick={() => setActivePage('errors')}
                className="text-xs text-purple-400 hover:text-purple-300 cursor-pointer flex items-center gap-1"
              >
                <span>View Error Hub</span>
                <ArrowRight className="w-3 h-3" />
              </button>
            </div>

            {stats.recent_ai_sessions.length === 0 ? (
              <p className="text-xs text-slate-500 italic py-6 text-center">
                No AI error analyses recorded yet. Click &quot;Explain with AI&quot; on any compiler error!
              </p>
            ) : (
              <div className="space-y-2.5">
                {stats.recent_ai_sessions.map((s: AIDebugSessionItem) => (
                  <div
                    key={s.id}
                    className="p-3 rounded-xl bg-slate-950/60 border border-slate-800/80 flex items-center justify-between gap-3 text-xs"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-purple-500/20 text-purple-300">
                          {s.diagnostic_code}
                        </span>
                        <span
                          className={`px-1.5 py-0.5 rounded text-[9px] uppercase font-semibold ${
                            s.status === 'verified'
                              ? 'bg-emerald-500/20 text-emerald-300'
                              : s.status === 'accepted'
                              ? 'bg-cyan-500/20 text-cyan-300'
                              : 'bg-slate-800 text-slate-400'
                          }`}
                        >
                          {s.status}
                        </span>
                        <span className="text-[10px] text-slate-500">
                          Line {s.diagnostic_line ?? '?'}
                        </span>
                      </div>
                      <p className="text-[11px] text-slate-300 line-clamp-1">
                        {s.explanation}
                      </p>
                    </div>

                    {s.suggested_code && (
                      <button
                        onClick={() => handleOpenSourceInEditor(s.suggested_code!)}
                        className="px-2.5 py-1 rounded-lg text-[11px] font-medium text-emerald-300 bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-500/20 cursor-pointer transition-colors shrink-0"
                      >
                        Inspect Fix
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
