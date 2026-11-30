import React from 'react';
import {
  Activity,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Server,
  Layers,
  Cpu,
  Sparkles,
  Network,
  Scale,
  Code2,
  Workflow
} from 'lucide-react';
import { StatusBadge } from '../../components/common/StatusBadge';
import { formatDateTime } from '../../utils/formatters';
import type { UseHealthCheckResult } from '../../hooks/useHealthCheck';
import { apiClient } from '../../services/api';

interface HealthStatusCardProps {
  health: UseHealthCheckResult;
}

export const HealthStatusCard: React.FC<HealthStatusCardProps> = ({ health }) => {
  const { state, data, error, lastChecked, refetch, latencyMs } = health;

  const getSubsystemIcon = (key: string) => {
    switch (key) {
      case 'compiler_core':
        return <Cpu className="w-5 h-5 text-indigo-400" />;
      case 'ai_engine':
        return <Sparkles className="w-5 h-5 text-purple-400" />;
      case 'visualization_engine':
        return <Network className="w-5 h-5 text-cyan-400" />;
      case 'comparison_engine':
        return <Scale className="w-5 h-5 text-emerald-400" />;
      default:
        return <Layers className="w-5 h-5 text-slate-400" />;
    }
  };

  const getSubsystemBadgeVariant = (status: string) => {
    switch (status) {
      case 'ready':
        return 'success';
      case 'scaffolded':
        return 'info';
      case 'pending_integration':
        return 'warning';
      default:
        return 'neutral';
    }
  };

  return (
    <div className="space-y-6">
      {/* Primary Connection Banner */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl backdrop-blur-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-800">
          <div className="flex items-center gap-3">
            <div className={`p-2.5 rounded-lg ${
              state === 'success'
                ? 'bg-emerald-500/10 text-emerald-400'
                : state === 'error'
                ? 'bg-rose-500/10 text-rose-400'
                : 'bg-amber-500/10 text-amber-400'
            }`}>
              <Server className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                FastAPI Backend Communication
                {state === 'success' && (
                  <StatusBadge status="Connected" variant="success" pulse />
                )}
                {state === 'loading' && (
                  <StatusBadge status="Checking..." variant="warning" pulse />
                )}
                {state === 'error' && (
                  <StatusBadge status="Disconnected" variant="error" />
                )}
              </h2>
              <p className="text-sm text-slate-400">
                Target Endpoint: <code className="text-slate-300 text-xs bg-slate-800/80 px-2 py-0.5 rounded">{apiClient.getBaseUrl()}/api/health</code>
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {lastChecked && (
              <span className="text-xs text-slate-400 hidden sm:inline">
                Last checked: {lastChecked.toLocaleTimeString()}
              </span>
            )}
            <button
              onClick={() => refetch()}
              disabled={state === 'loading'}
              className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-sm font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 hover:border-slate-600 transition-colors disabled:opacity-50 cursor-pointer"
            >
              <RefreshCw className={`w-4 h-4 ${state === 'loading' ? 'animate-spin text-amber-400' : ''}`} />
              Re-test Connection
            </button>
          </div>
        </div>

        {/* State Content */}
        {state === 'loading' && (
          <div className="py-12 flex flex-col items-center justify-center text-center">
            <div className="relative mb-4">
              <div className="w-12 h-12 rounded-full border-2 border-indigo-500/20 border-t-indigo-500 animate-spin" />
            </div>
            <p className="text-slate-300 font-medium">Connecting to NeuroCompiler Backend...</p>
            <p className="text-xs text-slate-500 mt-1">Verifying API health and subsystem boundaries</p>
          </div>
        )}

        {state === 'error' && (
          <div className="py-6 space-y-4">
            <div className="p-4 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-300 flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 mt-0.5 shrink-0 text-rose-400" />
              <div className="space-y-1">
                <p className="font-medium text-sm">Backend Service Unavailable</p>
                <p className="text-xs text-rose-300/80">{error}</p>
              </div>
            </div>

            <div className="bg-slate-950/60 p-4 rounded-lg border border-slate-800 text-xs text-slate-300 space-y-2">
              <p className="font-semibold text-slate-200 flex items-center gap-1.5">
                <Activity className="w-4 h-4 text-amber-400" />
                Troubleshooting Checklist:
              </p>
              <ul className="list-disc list-inside space-y-1 text-slate-400">
                <li>Ensure the FastAPI server is running: <code className="bg-slate-800 px-1 py-0.5 rounded text-indigo-300">cd backend; python -m uvicorn app.main:app --reload --port 8000</code></li>
                <li>Verify your browser allows requests to <code className="bg-slate-800 px-1 py-0.5 rounded text-indigo-300">http://127.0.0.1:8000</code></li>
                <li>Check CORS configurations match the frontend port</li>
              </ul>
            </div>
          </div>
        )}

        {state === 'success' && data && (
          <div className="pt-6 space-y-6">
            {/* Metadata Summary Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="bg-slate-950/50 p-3 rounded-lg border border-slate-800/80">
                <span className="text-xs text-slate-400 block mb-1">API Status</span>
                <span className="text-sm font-semibold text-emerald-400 flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4" />
                  {data.status.toUpperCase()}
                </span>
              </div>
              <div className="bg-slate-950/50 p-3 rounded-lg border border-slate-800/80">
                <span className="text-xs text-slate-400 block mb-1">Backend Version</span>
                <span className="text-sm font-semibold text-slate-200">v{data.version}</span>
              </div>
              <div className="bg-slate-950/50 p-3 rounded-lg border border-slate-800/80">
                <span className="text-xs text-slate-400 block mb-1">Environment</span>
                <span className="text-sm font-semibold text-indigo-400 capitalize">{data.environment}</span>
              </div>
              <div className="bg-slate-950/50 p-3 rounded-lg border border-slate-800/80">
                <span className="text-xs text-slate-400 block mb-1">Ping Latency</span>
                <span className="text-sm font-semibold text-slate-200">
                  {latencyMs !== null ? `${latencyMs} ms` : 'N/A'}
                </span>
              </div>
            </div>

            {/* Subsystems Architecture Grid */}
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3 flex items-center gap-2">
                <Layers className="w-4 h-4 text-indigo-400" />
                Architectural Subsystems & Boundaries
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {Object.entries(data.subsystems || {}).map(([key, sub]) => (
                  <div
                    key={key}
                    className="p-3.5 rounded-lg bg-slate-950/40 border border-slate-800/80 hover:border-slate-700 transition-colors"
                  >
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2.5">
                        {getSubsystemIcon(key)}
                        <span className="text-sm font-medium text-slate-200">{sub.name}</span>
                      </div>
                      <StatusBadge
                        status={sub.status.replace(/_/g, ' ')}
                        variant={getSubsystemBadgeVariant(sub.status)}
                      />
                    </div>
                    <p className="text-xs text-slate-400 leading-relaxed">
                      {sub.description}
                    </p>
                  </div>
                ))}
              </div>
            </div>

            <div className="text-xs text-slate-500 pt-2 flex items-center justify-between border-t border-slate-800">
              <span>Timestamp: {formatDateTime(data.timestamp)}</span>
              <span>NeuroCompiler Engine v1.0.0</span>
            </div>
          </div>
        )}
      </div>

      {/* Technology Integration Verification Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl">
        <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
          <Activity className="w-4 h-4 text-indigo-400" />
          Tech Stack Verification &amp; Active Modules
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
          <div className="p-3 bg-slate-950/50 rounded-lg border border-slate-800 flex items-center gap-3">
            <div className="p-2 rounded bg-indigo-500/10 text-indigo-400">
              <Code2 className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs text-slate-400">Code Editor</p>
              <p className="text-sm font-medium text-slate-200">Monaco Editor</p>
              <span className="text-[10px] text-emerald-400">Active</span>
            </div>
          </div>

          <div className="p-3 bg-slate-950/50 rounded-lg border border-slate-800 flex items-center gap-3">
            <div className="p-2 rounded bg-cyan-500/10 text-cyan-400">
              <Workflow className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs text-slate-400">Tree Visualization</p>
              <p className="text-sm font-medium text-slate-200">React Flow</p>
              <span className="text-[10px] text-emerald-400">Active</span>
            </div>
          </div>

          <div className="p-3 bg-slate-950/50 rounded-lg border border-slate-800 flex items-center gap-3">
            <div className="p-2 rounded bg-purple-500/10 text-purple-400">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs text-slate-400">AI Integration</p>
              <p className="text-sm font-medium text-slate-200">Modular LLM Layer</p>
              <span className="text-[10px] text-emerald-400">Active</span>
            </div>
          </div>

          <div className="p-3 bg-slate-950/50 rounded-lg border border-slate-800 flex items-center gap-3">
            <div className="p-2 rounded bg-emerald-500/10 text-emerald-400">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs text-slate-400">Language Pipeline</p>
              <p className="text-sm font-medium text-slate-200">NeuroLang Engine</p>
              <span className="text-[10px] text-emerald-400">Active</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
