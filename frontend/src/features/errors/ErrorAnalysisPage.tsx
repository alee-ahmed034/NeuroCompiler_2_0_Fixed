import React, { useState, useEffect } from 'react';
import {
  AlertOctagon,
  CheckCircle2,
  HelpCircle,
  Lightbulb,
  Wrench,
  Check,
  ArrowRight,
  Sparkles,
  Loader2,
  Copy,
  AlertCircle,
  Play
} from 'lucide-react';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useStudio } from '../../context/StudioContext';
import type { UnifiedDiagnosticItem } from '../../types/compiler';

export const ErrorAnalysisPage: React.FC = () => {
  const {
    setActivePage,
    unifiedDiagnostics,
    selectedAIDiagnostic,
    aiAnalysisResult,
    isAILoading,
    aiError,
    isAIStale,
    explainDiagnostic,
    applySuggestedFix,
    activeFilename,
    triggerCompilation,
    isExecuting,
  } = useStudio();

  const [copied, setCopied] = useState<boolean>(false);
  const [selectedDiag, setSelectedDiag] = useState<UnifiedDiagnosticItem | null>(null);

  // Synchronize local selected diagnostic with StudioContext
  useEffect(() => {
    if (selectedAIDiagnostic) {
      setSelectedDiag(selectedAIDiagnostic);
    } else if (unifiedDiagnostics.length > 0 && !selectedDiag) {
      setSelectedDiag(unifiedDiagnostics[0]);
    }
  }, [selectedAIDiagnostic, unifiedDiagnostics, selectedDiag]);

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleSelectAndAnalyze = (diag: UnifiedDiagnosticItem) => {
    setSelectedDiag(diag);
    explainDiagnostic(diag);
  };

  const hasDiagnostics = unifiedDiagnostics.length > 0;
  const currentDiag = selectedDiag || (hasDiagnostics ? unifiedDiagnostics[0] : null);
  const isSelectedActiveForAI = currentDiag && selectedAIDiagnostic?.code === currentDiag.code;

  return (
    <div className="h-full flex flex-col p-4 space-y-4 overflow-hidden">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-xl bg-slate-900 border border-slate-800 shrink-0 shadow-lg">
        <div>
          <div className="flex items-center gap-2">
            <AlertOctagon className="w-5 h-5 text-rose-400" />
            <h2 className="text-base font-bold text-white tracking-tight">
              Diagnostic &amp; AI Error Analysis Studio
            </h2>
            <StatusBadge
              status={hasDiagnostics ? `${unifiedDiagnostics.length} Active Diagnostics` : "Clean Compilation"}
              variant={hasDiagnostics ? "error" : "success"}
            />
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Authoritative NeuroCompiler diagnostics grounded with Google Gemini pedagogical explanations and user-approved code patches.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setActivePage('studio')}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors cursor-pointer"
          >
            <span>Open in Compiler Studio</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Main Content Area */}
      {!hasDiagnostics ? (
        /* Empty / Clean State */
        <div className="flex-1 bg-slate-950 border border-slate-800 rounded-xl p-8 flex flex-col items-center justify-center text-center space-y-4">
          <div className="w-14 h-14 rounded-2xl bg-slate-900 border border-slate-800 flex items-center justify-center text-slate-500 shadow-xl">
            <CheckCircle2 className="w-8 h-8 text-emerald-400" />
          </div>

          <div className="max-w-md space-y-2">
            <h3 className="text-sm font-semibold text-slate-200">
              No Active Compiler Diagnostics
            </h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              NeuroCompiler detected zero lexical, syntax, semantic, or runtime errors in <code className="text-slate-300 font-mono">{activeFilename}</code>.
            </p>
          </div>

          <div className="pt-2 flex items-center gap-3">
            <button
              onClick={triggerCompilation}
              disabled={isExecuting}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white shadow-md shadow-emerald-600/20 transition-all cursor-pointer disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5" />
              <span>{isExecuting ? 'Running Compilation...' : 'Re-run Compilation'}</span>
            </button>

            <button
              onClick={() => setActivePage('studio')}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-medium bg-slate-900 hover:bg-slate-800 text-slate-300 border border-slate-800 transition-colors cursor-pointer"
            >
              <span>Return to Studio</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      ) : (
        /* Real Diagnostic Explorer */
        <div className="flex-1 grid grid-cols-1 md:grid-cols-12 gap-4 min-h-0 overflow-hidden">
          {/* Left Column: Authoritative Diagnostic Catalog (5 cols) */}
          <div className="md:col-span-5 bg-slate-950 border border-slate-800 rounded-xl flex flex-col overflow-hidden shadow-xl">
            <div className="h-10 bg-slate-900 border-b border-slate-800 px-3.5 flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-200">
                Compiler Diagnostics ({unifiedDiagnostics.length})
              </span>
              <span className="text-[10px] text-rose-400 bg-rose-500/10 px-2 py-0.5 rounded border border-rose-500/20 font-medium">
                Authoritative
              </span>
            </div>

            <div className="flex-1 p-3 space-y-2 overflow-y-auto">
              {unifiedDiagnostics.map((err, idx) => {
                const isSelected = (currentDiag?.code === err.code && currentDiag?.line === err.line) || (idx === 0 && !currentDiag);
                return (
                  <div
                    key={`${err.code}-${idx}`}
                    onClick={() => setSelectedDiag(err)}
                    className={`p-3 rounded-lg border transition-all cursor-pointer ${
                      isSelected
                        ? 'bg-rose-500/10 border-rose-500/40 shadow-sm'
                        : 'bg-slate-900/60 border-slate-800/80 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1.5">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-[10px] font-bold px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-300 border border-rose-500/30">
                          {err.code}
                        </span>
                        <span className="text-xs font-semibold text-slate-200 capitalize">
                          {err.stage} Stage
                        </span>
                      </div>
                      {err.line !== undefined && (
                        <span className="text-[10px] font-mono text-slate-400">
                          Line {err.line}{err.column !== undefined ? `:${err.column}` : ''}
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-300 font-medium line-clamp-2">
                      {err.message}
                    </p>
                    {err.context && (
                      <p className="text-[11px] text-slate-400 mt-1 font-mono bg-slate-950/80 p-1 rounded border border-slate-800 truncate">
                        {err.context}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Right Column: Grounded Gemini Explanation Breakdown (7 cols) */}
          <div className="md:col-span-7 bg-slate-950 border border-slate-800 rounded-xl flex flex-col overflow-hidden shadow-xl">
            {currentDiag ? (
              <div className="flex-1 p-5 overflow-y-auto space-y-4">
                {/* Error Header */}
                <div className="pb-3 border-b border-slate-800 flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-rose-500/20 text-rose-400 border border-rose-500/30">
                        {currentDiag.code}
                      </span>
                      <h3 className="text-sm font-bold text-white capitalize">
                        {currentDiag.stage} Error
                      </h3>
                    </div>
                    <p className="text-xs text-slate-400 font-mono mt-1">
                      Located in {activeFilename}
                      {currentDiag.line !== undefined ? ` at line ${currentDiag.line}` : ''}
                      {currentDiag.column !== undefined ? `, column ${currentDiag.column}` : ''}
                    </p>
                  </div>
                  <StatusBadge
                    status={currentDiag.severity.toUpperCase()}
                    variant={currentDiag.severity === 'warning' ? 'warning' : currentDiag.severity === 'info' ? 'info' : 'error'}
                  />
                </div>

                {/* Compiler Diagnostic Output Box */}
                <div className="p-3 rounded-lg bg-slate-900 border border-slate-800 space-y-1">
                  <span className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider block">
                    Authoritative NeuroCompiler Diagnostic
                  </span>
                  <code className="text-xs text-rose-400 font-mono block">
                    {currentDiag.message}
                  </code>
                  {currentDiag.context && (
                    <span className="text-[11px] text-slate-400 font-mono block mt-1">
                      Context: {currentDiag.context}
                    </span>
                  )}
                </div>

                {/* Stale Warning Banner */}
                {isAIStale && isSelectedActiveForAI && (
                  <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs flex items-start gap-2">
                    <AlertCircle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                    <div>
                      <span className="font-semibold block">Source Code Modified</span>
                      <span>The source code has changed since this explanation was generated. Re-run compilation to refresh.</span>
                    </div>
                  </div>
                )}

                {/* AI Explanation Content */}
                {isAILoading && isSelectedActiveForAI ? (
                  <div className="py-12 flex flex-col items-center justify-center text-center space-y-3">
                    <Loader2 className="w-8 h-8 text-purple-400 animate-spin" />
                    <h4 className="text-xs font-semibold text-slate-200">Consulting Gemini AI...</h4>
                    <p className="text-xs text-slate-400 max-w-xs">
                      Re-verifying diagnostic against compiler pipeline and synthesizing grounded fix.
                    </p>
                  </div>
                ) : aiError && isSelectedActiveForAI ? (
                  <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs space-y-2">
                    <span className="font-semibold block text-rose-400">AI Service Response Error</span>
                    <p className="text-slate-300">{aiError}</p>
                    <button
                      onClick={() => handleSelectAndAnalyze(currentDiag)}
                      className="mt-2 inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-900 hover:bg-slate-800 text-purple-300 border border-purple-500/30 cursor-pointer"
                    >
                      <Sparkles className="w-3.5 h-3.5 text-purple-400" />
                      <span>Retry Analysis</span>
                    </button>
                  </div>
                ) : aiAnalysisResult && isSelectedActiveForAI ? (
                  <div className="space-y-4 animate-in fade-in duration-150">
                    {/* 1. Plain Explanation */}
                    <div className="p-3.5 rounded-xl bg-purple-950/20 border border-purple-500/30 space-y-1.5">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-1.5 text-xs font-semibold text-purple-300">
                          <HelpCircle className="w-4 h-4 text-purple-400" />
                          <span>1. Plain English Explanation</span>
                        </div>
                        <span className="text-[10px] font-semibold uppercase px-1.5 py-0.5 rounded bg-purple-500/20 text-purple-300 border border-purple-500/30">
                          Confidence: {aiAnalysisResult.confidence}
                        </span>
                      </div>
                      <p className="text-xs text-slate-200 leading-relaxed">
                        {aiAnalysisResult.explanation}
                      </p>
                    </div>

                    {/* 2. Why It Happened */}
                    <div className="p-3.5 rounded-xl bg-slate-900 border border-slate-800 space-y-1.5">
                      <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-400">
                        <Lightbulb className="w-4 h-4" />
                        <span>2. Why This Error Occurred</span>
                      </div>
                      <p className="text-xs text-slate-300 leading-relaxed">
                        {aiAnalysisResult.why}
                      </p>
                    </div>

                    {/* 3. Suggested Fix */}
                    <div className="p-3.5 rounded-xl bg-slate-900 border border-slate-800 space-y-1.5">
                      <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-400">
                        <Wrench className="w-4 h-4" />
                        <span>3. Suggested Fix</span>
                      </div>
                      <p className="text-xs text-slate-300 leading-relaxed">
                        {aiAnalysisResult.suggested_fix}
                      </p>
                    </div>

                    {/* 4. Suggested Code Fix & Explicit User Action */}
                    {aiAnalysisResult.suggested_code && (
                      <div className="p-3.5 rounded-xl bg-slate-900 border border-slate-800 space-y-2.5">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                            <Check className="w-4 h-4 text-emerald-400" />
                            <span>4. Proposed Code Replacement</span>
                          </span>
                          <button
                            onClick={() => handleCopy(aiAnalysisResult.suggested_code!)}
                            className="text-[11px] text-slate-400 hover:text-white bg-slate-800 px-2 py-0.5 rounded transition-colors cursor-pointer inline-flex items-center gap-1"
                          >
                            <Copy className="w-3 h-3" />
                            <span>{copied ? 'Copied!' : 'Copy'}</span>
                          </button>
                        </div>

                        <pre className="text-[11px] font-mono bg-slate-950 p-3 rounded-lg border border-slate-800 text-slate-300 overflow-x-auto leading-relaxed max-h-56">
                          {aiAnalysisResult.suggested_code}
                        </pre>

                        <div className="pt-1 flex flex-col sm:flex-row items-center gap-2">
                          <button
                            onClick={applySuggestedFix}
                            disabled={isAIStale}
                            className="w-full sm:w-auto flex-1 inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white shadow-md shadow-emerald-600/20 transition-all cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
                          >
                            <Check className="w-3.5 h-3.5" />
                            <span>{isAIStale ? 'Fix Stale (Source Edited)' : 'Apply Suggested Fix'}</span>
                          </button>

                          <button
                            onClick={() => setActivePage('studio')}
                            className="w-full sm:w-auto inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium bg-slate-900 hover:bg-slate-800 text-slate-300 border border-slate-800 transition-colors cursor-pointer"
                          >
                            <span>Review in Studio</span>
                            <ArrowRight className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  /* Standby for this diagnostic */
                  <div className="p-6 rounded-xl bg-slate-900/50 border border-slate-800 text-center space-y-3">
                    <Sparkles className="w-6 h-6 text-purple-400 mx-auto" />
                    <h4 className="text-xs font-semibold text-slate-200">
                      Explain Diagnostic [{currentDiag.code}] with Gemini
                    </h4>
                    <p className="text-xs text-slate-400 max-w-sm mx-auto">
                      Click below to request a grounded pedagogical analysis, root cause explanation, and proposed fix from Gemini AI.
                    </p>
                    <button
                      onClick={() => handleSelectAndAnalyze(currentDiag)}
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold bg-purple-600 hover:bg-purple-500 text-white shadow-md shadow-purple-600/20 transition-all cursor-pointer"
                    >
                      <Sparkles className="w-3.5 h-3.5" />
                      <span>Explain with AI</span>
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-500">
                Select an error from the left list to inspect details.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

