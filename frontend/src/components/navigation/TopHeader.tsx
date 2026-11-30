import React from 'react';
import {
  Play,
  Sparkles,
  ChevronRight,
  Save,
  RotateCcw,
  Bot,
  Terminal,
  Layers,
  Settings,
  ChevronDown,
  Loader2
} from 'lucide-react';
import { useStudio } from '../../context/StudioContext';
import { StatusBadge } from '../common/StatusBadge';
import { Tooltip } from '../common/Tooltip';
import type { UseHealthCheckResult } from '../../hooks/useHealthCheck';

interface TopHeaderProps {
  health: UseHealthCheckResult;
}

export const TopHeader: React.FC<TopHeaderProps> = ({ health }) => {
  const {
    activePage,
    activeFilename,
    isDirty,
    saveCode,
    resetCode,
    triggerCompilation,
    triggerAnalysis,
    isExecuting,
    isAIPanelOpen,
    toggleAIPanel,
    isDiagnosticsOpen,
    toggleDiagnosticsOpen,
    isPipelineExpanded,
    togglePipelineExpanded,
    setIsSettingsOpen,
    setIsHealthModalOpen,
  } = useStudio();

  const getPageTitle = () => {
    switch (activePage) {
      case 'studio':
        return 'Compiler Studio';
      case 'visualizer':
        return 'Stage Visualizer';
      case 'errors':
        return 'Error Analysis';
      case 'docs':
        return 'NeuroLang Documentation';
      case 'learning':
        return 'Learning Center';
      default:
        return 'NeuroCompiler';
    }
  };

  return (
    <header className="h-14 bg-slate-900/90 border-b border-slate-800/80 px-4 flex items-center justify-between select-none z-20 shrink-0 backdrop-blur-md">
      {/* Left: Breadcrumbs & Active File */}
      <div className="flex items-center gap-2.5 min-w-0">
        <div className="flex items-center gap-1.5 text-xs font-medium text-slate-400">
          <span>Studio</span>
          <ChevronRight className="w-3.5 h-3.5 text-slate-600" />
          <span className="text-slate-200 font-semibold">{getPageTitle()}</span>
        </div>

        {activePage === 'studio' && (
          <div className="hidden sm:flex items-center gap-2 ml-3 pl-3 border-l border-slate-800">
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-slate-300 flex items-center gap-1.5">
              {activeFilename}
              {isDirty && (
                <span
                  className="w-1.5 h-1.5 rounded-full bg-amber-400"
                  title="Unsaved changes"
                />
              )}
            </span>

            {/* Language Selector Indicator */}
            <div className="flex items-center gap-1 px-2 py-0.5 rounded bg-indigo-500/10 border border-indigo-500/20 text-indigo-300 text-[11px] font-medium">
              <span>NeuroLang</span>
              <span className="text-[10px] text-indigo-400/80">(C-like)</span>
              <ChevronDown className="w-3 h-3 text-indigo-400 ml-0.5 opacity-70" />
            </div>
          </div>
        )}
      </div>

      {/* Center/Actions: Compiler Controls (when on studio) */}
      {activePage === 'studio' && (
        <div className="flex items-center gap-2">
          {/* Analyze Code Trigger */}
          <Tooltip content="Request AI-assisted code & syntax analysis" position="bottom">
            <button
              onClick={triggerAnalysis}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-purple-600/15 hover:bg-purple-600/25 text-purple-300 border border-purple-500/30 hover:border-purple-500/50 transition-all cursor-pointer shadow-sm"
            >
              <Sparkles className="w-3.5 h-3.5 text-purple-400" />
              <span className="hidden md:inline">Analyze Code</span>
            </button>
          </Tooltip>

          {/* Run Compilation Trigger */}
          <Tooltip content="Execute formal compilation & NeuroVM pipeline" position="bottom">
            <button
              onClick={triggerCompilation}
              disabled={isExecuting}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold text-white shadow-md transition-all cursor-pointer ${
                isExecuting
                  ? 'bg-emerald-700/80 cursor-wait'
                  : 'bg-emerald-600 hover:bg-emerald-500 shadow-emerald-600/20 active:scale-98'
              }`}
            >
              {isExecuting ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <Play className="w-3.5 h-3.5 fill-current" />
              )}
              <span>{isExecuting ? 'Running...' : 'Run'}</span>
            </button>
          </Tooltip>

          <div className="hidden lg:flex items-center gap-1 ml-1 pl-2 border-l border-slate-800">
            <Tooltip content="Save current buffer" position="bottom">
              <button
                onClick={saveCode}
                className="p-1.5 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded-lg transition-colors cursor-pointer"
                aria-label="Save file"
              >
                <Save className="w-4 h-4" />
              </button>
            </Tooltip>
            <Tooltip content="Reset buffer to sample starter" position="bottom">
              <button
                onClick={resetCode}
                className="p-1.5 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded-lg transition-colors cursor-pointer"
                aria-label="Reset code"
              >
                <RotateCcw className="w-4 h-4" />
              </button>
            </Tooltip>
          </div>
        </div>
      )}

      {/* Right: Layout toggles & Backend Health */}
      <div className="flex items-center gap-2.5">
        {activePage === 'studio' && (
          <div className="hidden md:flex items-center gap-1 bg-slate-950/60 p-1 rounded-lg border border-slate-800">
            <Tooltip
              content={isPipelineExpanded ? 'Hide Pipeline Bar' : 'Show Pipeline Bar'}
              position="bottom"
            >
              <button
                onClick={togglePipelineExpanded}
                className={`p-1.5 rounded transition-colors cursor-pointer ${
                  isPipelineExpanded
                    ? 'text-indigo-400 bg-indigo-500/10'
                    : 'text-slate-500 hover:text-slate-300'
                }`}
                aria-label="Toggle pipeline bar"
              >
                <Layers className="w-3.5 h-3.5" />
              </button>
            </Tooltip>

            <Tooltip
              content={isDiagnosticsOpen ? 'Hide Diagnostics Panel' : 'Show Diagnostics Panel'}
              position="bottom"
            >
              <button
                onClick={toggleDiagnosticsOpen}
                className={`p-1.5 rounded transition-colors cursor-pointer ${
                  isDiagnosticsOpen
                    ? 'text-indigo-400 bg-indigo-500/10'
                    : 'text-slate-500 hover:text-slate-300'
                }`}
                aria-label="Toggle diagnostics panel"
              >
                <Terminal className="w-3.5 h-3.5" />
              </button>
            </Tooltip>

            <Tooltip
              content={isAIPanelOpen ? 'Hide AI Assistant' : 'Show AI Assistant'}
              position="bottom"
            >
              <button
                onClick={toggleAIPanel}
                className={`p-1.5 rounded transition-colors cursor-pointer ${
                  isAIPanelOpen
                    ? 'text-purple-400 bg-purple-500/10'
                    : 'text-slate-500 hover:text-slate-300'
                }`}
                aria-label="Toggle AI assistant"
              >
                <Bot className="w-3.5 h-3.5" />
              </button>
            </Tooltip>
          </div>
        )}

        {/* Live Backend Connection Indicator */}
        <Tooltip content="Click to view backend architecture & health details" position="bottom">
          <div
            onClick={() => setIsHealthModalOpen(true)}
            className="flex items-center gap-2 px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800 hover:border-slate-700 transition-colors cursor-pointer"
          >
            <span className="text-[11px] text-slate-400 hidden xl:inline">Backend:</span>
            <StatusBadge
              status={
                health.state === 'success'
                  ? health.latencyMs !== null
                    ? `${health.latencyMs}ms`
                    : 'Online'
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
        </Tooltip>

        <Tooltip content="Settings" position="bottom">
          <button
            onClick={() => setIsSettingsOpen(true)}
            className="p-1.5 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded-lg transition-colors cursor-pointer"
            aria-label="Open settings"
          >
            <Settings className="w-4 h-4" />
          </button>
        </Tooltip>
      </div>
    </header>
  );
};
