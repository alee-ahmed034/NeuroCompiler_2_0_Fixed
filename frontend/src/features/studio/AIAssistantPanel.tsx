import React, { useState } from 'react';
import { useStudio } from '../../context/StudioContext';
import {
  Sparkles,
  Bot,
  PanelRightClose,
  HelpCircle,
  Lightbulb,
  Wrench,
  Check,
  AlertCircle,
  Loader2,
  Copy,
  ArrowRight,
  ShieldAlert,
  RotateCcw
} from 'lucide-react';
import { Tooltip } from '../../components/common/Tooltip';

export const AIAssistantPanel: React.FC = () => {
  const {
    isAIPanelOpen,
    toggleAIPanel,
    triggerAnalysis,
    selectedAIDiagnostic,
    aiAnalysisResult,
    isAILoading,
    aiError,
    isAIStale,
    applySuggestedFix,
    clearAIAnalysis,
    triggerCompilation,
  } = useStudio();

  const [copied, setCopied] = useState<boolean>(false);

  if (!isAIPanelOpen) return null;

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <aside className="w-80 lg:w-96 bg-slate-950 border border-slate-800/80 rounded-xl flex flex-col overflow-hidden shadow-xl select-none shrink-0 transition-all duration-200">
      {/* Header */}
      <div className="h-10 bg-slate-900 border-b border-slate-800 px-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-5 h-5 rounded-md bg-gradient-to-tr from-purple-600 to-indigo-500 flex items-center justify-center text-white shadow-sm shadow-purple-500/20">
            <Bot className="w-3.5 h-3.5" />
          </div>
          <span className="text-xs font-bold text-white tracking-tight flex items-center gap-1.5">
            Neuro AI Assistant
          </span>
          <span className="text-[10px] text-purple-400 bg-purple-500/10 px-1.5 py-0.2 rounded font-medium border border-purple-500/20">
            Gemini
          </span>
        </div>

        <div className="flex items-center gap-1">
          {aiAnalysisResult && (
            <Tooltip content="Clear Analysis" position="bottom">
              <button
                onClick={clearAIAnalysis}
                className="p-1.5 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded transition-colors cursor-pointer"
                aria-label="Clear analysis"
              >
                <RotateCcw className="w-3.5 h-3.5" />
              </button>
            </Tooltip>
          )}

          <Tooltip content="Collapse AI Panel" position="bottom">
            <button
              onClick={toggleAIPanel}
              className="p-1.5 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded transition-colors cursor-pointer"
              aria-label="Collapse panel"
            >
              <PanelRightClose className="w-3.5 h-3.5" />
            </button>
          </Tooltip>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {/* State 1: Loading */}
        {isAILoading && (
          <div className="h-full flex flex-col items-center justify-center text-center py-12 px-4 space-y-3">
            <Loader2 className="w-8 h-8 text-purple-400 animate-spin" />
            <h3 className="text-sm font-semibold text-slate-200">
              Consulting Gemini AI...
            </h3>
            <p className="text-xs text-slate-400 max-w-xs leading-relaxed">
              Verifying compiler diagnostic{' '}
              {selectedAIDiagnostic?.code && (
                <span className="font-mono text-purple-300 font-semibold">
                  [{selectedAIDiagnostic.code}]
                </span>
              )}{' '}
              against source code and generating pedagogical explanation.
            </p>
          </div>
        )}

        {/* State 2: Error */}
        {!isAILoading && aiError && (
          <div className="space-y-3 animate-in fade-in duration-150">
            <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs space-y-2">
              <div className="flex items-center gap-2 font-semibold text-rose-400">
                <ShieldAlert className="w-4 h-4 shrink-0" />
                <span>AI Error Analysis Unavailable</span>
              </div>
              <p className="leading-relaxed text-slate-300">{aiError}</p>
            </div>

            <button
              onClick={triggerAnalysis}
              className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium bg-slate-900 hover:bg-slate-800 text-purple-300 border border-purple-500/30 transition-colors cursor-pointer"
            >
              <Sparkles className="w-3.5 h-3.5 text-purple-400" />
              <span>Retry Analysis</span>
            </button>
          </div>
        )}

        {/* State 3: Active AI Analysis Result */}
        {!isAILoading && !aiError && aiAnalysisResult && (
          <div className="space-y-3.5 animate-in fade-in duration-150">
            {/* Stale Warning Banner */}
            {isAIStale && (
              <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 text-[11px] flex items-start gap-2">
                <AlertCircle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                <div>
                  <span className="font-semibold block">Source Code Modified</span>
                  <span>This analysis describes an earlier version of your code. Re-run compilation to update.</span>
                </div>
              </div>
            )}

            {/* Diagnostic Context Pill */}
            {selectedAIDiagnostic && (
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[10px] font-bold px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-400 border border-rose-500/30">
                    {selectedAIDiagnostic.code}
                  </span>
                  <span className="text-slate-300 font-medium capitalize">
                    {selectedAIDiagnostic.stage} Stage Error
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  {aiAnalysisResult.is_fallback ? (
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-indigo-500/10 text-indigo-300 border border-indigo-500/20" title="Offline pedagogical diagnostic engine active">
                      Compiler Engine
                    </span>
                  ) : (
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-purple-500/10 text-purple-300 border border-purple-500/20">
                      Gemini AI
                    </span>
                  )}
                  {selectedAIDiagnostic.line !== undefined && (
                    <span className="font-mono text-[10px] text-slate-400">
                      Line {selectedAIDiagnostic.line}
                      {selectedAIDiagnostic.column !== undefined ? `:${selectedAIDiagnostic.column}` : ''}
                    </span>
                  )}
                </div>
              </div>
            )}

            {/* 1. Plain Explanation */}
            <div className="p-3 rounded-xl bg-slate-900/90 border border-slate-800 space-y-1.5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-purple-300">
                  <HelpCircle className="w-4 h-4 text-purple-400" />
                  <span>1. Explanation</span>
                </div>
                <span className="text-[10px] font-semibold uppercase px-1.5 py-0.5 rounded bg-purple-500/15 text-purple-300 border border-purple-500/25">
                  Confidence: {aiAnalysisResult.confidence}
                </span>
              </div>
              <p className="text-xs text-slate-200 leading-relaxed">
                {aiAnalysisResult.explanation}
              </p>
            </div>

            {/* 2. Why It Happened */}
            <div className="p-3 rounded-xl bg-slate-900/90 border border-slate-800 space-y-1.5">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-400">
                <Lightbulb className="w-4 h-4" />
                <span>2. Why It Happened</span>
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                {aiAnalysisResult.why}
              </p>
            </div>

            {/* 3. Suggested Fix */}
            <div className="p-3 rounded-xl bg-slate-900/90 border border-slate-800 space-y-1.5">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-400">
                <Wrench className="w-4 h-4" />
                <span>3. Suggested Fix</span>
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                {aiAnalysisResult.suggested_fix}
              </p>
            </div>

            {/* 4. Suggested Code Fix Preview & Explicit User Approval */}
            {aiAnalysisResult.suggested_code && (
              <div className="p-3 rounded-xl bg-slate-900/90 border border-slate-800 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                    <Check className="w-4 h-4 text-emerald-400" />
                    4. Proposed Code Replacement
                  </span>
                  <button
                    onClick={() => handleCopy(aiAnalysisResult.suggested_code!)}
                    className="text-[11px] text-slate-400 hover:text-white bg-slate-800 px-2 py-0.5 rounded transition-colors cursor-pointer inline-flex items-center gap-1"
                  >
                    <Copy className="w-3 h-3" />
                    <span>{copied ? 'Copied!' : 'Copy'}</span>
                  </button>
                </div>

                <pre className="text-[11px] font-mono bg-slate-950 p-2.5 rounded-lg border border-slate-800 text-slate-300 overflow-x-auto leading-relaxed max-h-48">
                  {aiAnalysisResult.suggested_code}
                </pre>

                {/* Explicit Action: Apply Suggested Fix */}
                <div className="pt-1">
                  <button
                    onClick={applySuggestedFix}
                    disabled={isAIStale}
                    className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white shadow-md shadow-emerald-600/20 transition-all cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    <Check className="w-3.5 h-3.5" />
                    <span>{isAIStale ? 'Fix Stale (Source Edited)' : 'Apply Suggested Fix'}</span>
                  </button>
                  <p className="text-[10px] text-slate-500 text-center mt-1">
                    Updates editor buffer. The error is only resolved when re-verified by the compiler.
                  </p>
                </div>
              </div>
            )}

            {/* Re-verify Action */}
            <button
              onClick={triggerCompilation}
              className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-slate-300 hover:text-white bg-slate-900 hover:bg-slate-800 border border-slate-800 transition-colors cursor-pointer"
            >
              <span>Re-run Compiler to Verify</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        )}

        {/* State 4: Standby / Empty State */}
        {!isAILoading && !aiError && !aiAnalysisResult && (
          <div className="h-full flex flex-col items-center justify-center text-center py-10 px-4 space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400 shadow-lg shadow-purple-500/5">
              <Sparkles className="w-6 h-6" />
            </div>

            <div className="space-y-1.5 max-w-xs">
              <h3 className="text-sm font-semibold text-slate-200">
                Grounded Gemini Error Assistant
              </h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Run the compiler on your code. For any compiler error, click{' '}
                <span className="text-purple-300 font-medium">&apos;Explain with AI&apos;</span> in the diagnostics panel for plain-language explanations and verified code corrections.
              </p>
            </div>

            <div className="pt-2 w-full space-y-2">
              <button
                onClick={triggerAnalysis}
                className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium bg-slate-900 hover:bg-slate-800 text-purple-300 border border-purple-500/30 transition-colors cursor-pointer"
              >
                <Sparkles className="w-3.5 h-3.5 text-purple-400" />
                <span>Explain Active Diagnostic</span>
              </button>
            </div>

            <div className="p-3 rounded-lg bg-slate-900/60 border border-slate-800/80 text-[11px] text-slate-400 text-left space-y-1 w-full">
              <span className="font-semibold text-slate-300 block">AI Error Guidance:</span>
              <ul className="list-disc list-inside space-y-0.5 text-slate-400">
                <li>Plain-language error translation</li>
                <li>Grammar and type-checker root causes</li>
                <li>User-approved code fix review</li>
                <li>Rigorous compiler re-verification</li>
              </ul>
            </div>
          </div>
        )}
      </div>

      {/* Footer Info */}
      <div className="h-7 bg-slate-900/90 border-t border-slate-800 px-3 flex items-center justify-between text-[10px] text-slate-500">
        <span>Neuro AI Studio Layer</span>
        <span>Grounded AI Analysis</span>
      </div>
    </aside>
  );
};

