import React, { useState } from 'react';
import { useStudio } from '../../context/StudioContext';
import {
  Terminal,
  AlertTriangle,
  Binary,
  Layers,
  ChevronDown,
  Maximize2,
  Minimize2,
  CheckCircle2,
  Loader2,
  Trash2,
  XCircle,
  Play,
  RefreshCw,
  Sparkles
} from 'lucide-react';
import { Tooltip } from '../../components/common/Tooltip';
import type { DiagnosticsTabId } from '../../types/studio';

// Category tag colors for token categories
const CATEGORY_STYLES: Record<string, string> = {
  KEYWORD:    'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30',
  IDENTIFIER: 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30',
  LITERAL:    'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30',
  OPERATOR:   'bg-amber-500/20 text-amber-300 border border-amber-500/30',
  DELIMITER:  'bg-slate-500/20 text-slate-300 border border-slate-500/30',
  COMMENT:    'bg-purple-500/20 text-purple-300 border border-purple-500/30',
};

function getCategoryStyle(cat: string): string {
  return CATEGORY_STYLES[cat.toUpperCase()] ?? 'bg-slate-700/40 text-slate-400 border border-slate-600/40';
}

function getErrorTypeLabel(stage: string, code: string, message: string): string {
  if (stage === 'lexer') return 'Lexical Error';
  if (stage === 'parser') return 'Syntax Error';
  if (stage === 'runtime') return 'Runtime Error';
  if (stage === 'network') return 'Connection Error';
  if (stage === 'semantic') {
    const typeCodes = new Set(['S3003', 'S3004', 'S3008', 'S3010']);
    if (typeCodes.has(code) || message.toLowerCase().includes('type')) {
      return 'Type Error';
    }
    return 'Semantic Error';
  }
  return 'Compiler Error';
}

export const DiagnosticsPanel: React.FC = () => {
  const {
    isDiagnosticsOpen,
    toggleDiagnosticsOpen,
    activeDiagnosticsTab,
    setActiveDiagnosticsTab,
    triggerCompilation,
    executionResult,
    unifiedDiagnostics,
    lastExecutionError,
    isExecuting,
    clearOutput,
    activeSessionId,
    waitingInputPrompt,
    isSubmittingInput,
    submitProgramInput,
    cancelProgramExecution,
    tokens,
    tokenStats,
    isTokensLoading,
    isTokensStale,
    refreshTokensAndAST,
    symbolTable,
    isSemanticLoading,
    refreshSemantics,
    code,
    explainDiagnostic,
    isAILoading,
    selectedAIDiagnostic,
  } = useStudio();

  const [isMaximized, setIsMaximized] = useState<boolean>(false);
  const [inputDraft, setInputDraft] = useState<string>('');

  if (!isDiagnosticsOpen) return null;

  const hasRealRun = executionResult !== null || lastExecutionError !== null;
  const diagnosticsCount = hasRealRun ? unifiedDiagnostics.length.toString() : '0';

  const outputCount = executionResult
    ? executionResult.program_output.length.toString()
    : undefined;

  const tokenCount = tokens.length > 0 ? tokens.length.toString() : undefined;

  const tabs: { id: DiagnosticsTabId; label: string; icon: React.ReactNode; count?: string }[] = [
    {
      id: 'diagnostics',
      label: 'Diagnostics',
      icon: <AlertTriangle className="w-3.5 h-3.5" />,
      count: diagnosticsCount,
    },
    {
      id: 'output',
      label: 'Console Output',
      icon: <Terminal className="w-3.5 h-3.5" />,
      count: outputCount,
    },
    {
      id: 'tokens',
      label: 'Token Stream',
      icon: <Binary className="w-3.5 h-3.5" />,
      count: tokenCount,
    },
    {
      id: 'symbols',
      label: 'Symbol Table',
      icon: <Layers className="w-3.5 h-3.5" />,
    },
  ];

  return (
    <div
      className={`bg-slate-950 border border-slate-800/80 rounded-xl flex flex-col overflow-hidden shadow-xl select-none transition-all duration-200 shrink-0 ${
        isMaximized ? 'h-96' : 'h-52'
      }`}
    >
      {/* Panel Header & Tabs */}
      <div className="h-9 bg-slate-900 border-b border-slate-800 px-3 flex items-center justify-between">
        {/* Tabs */}
        <div className="flex items-center gap-1 overflow-x-auto">
          {tabs.map((tab) => {
            const isActive = activeDiagnosticsTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveDiagnosticsTab(tab.id)}
                className={`flex items-center gap-1.5 px-3 py-1 rounded text-xs font-medium transition-colors cursor-pointer ${
                  isActive
                    ? 'bg-slate-950 text-indigo-400 border border-slate-800 font-semibold'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                }`}
              >
                {tab.icon}
                <span>{tab.label}</span>
                {tab.count !== undefined && (
                  <span
                    className={`text-[10px] px-1.5 rounded-full ${
                      isActive ? 'bg-indigo-500/20 text-indigo-300' : 'bg-slate-800 text-slate-500'
                    }`}
                  >
                    {tab.count}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Right Controls */}
        <div className="flex items-center gap-1">
          <Tooltip content={isMaximized ? 'Restore height' : 'Maximize panel'} position="top">
            <button
              onClick={() => setIsMaximized((prev) => !prev)}
              className="p-1 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded transition-colors cursor-pointer"
              aria-label="Maximize panel"
            >
              {isMaximized ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
            </button>
          </Tooltip>

          <Tooltip content="Collapse panel" position="top">
            <button
              onClick={toggleDiagnosticsOpen}
              className="p-1 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded transition-colors cursor-pointer"
              aria-label="Collapse panel"
            >
              <ChevronDown className="w-4 h-4" />
            </button>
          </Tooltip>
        </div>
      </div>

      {/* Tab Body Content */}
      <div className="flex-1 overflow-y-auto p-4">
        {/* TAB 1: DIAGNOSTICS */}
        {activeDiagnosticsTab === 'diagnostics' && (
          <div>
            {isExecuting ? (
              <div className="h-full flex flex-col items-center justify-center text-center py-8 space-y-3">
                <Loader2 className="w-7 h-7 text-indigo-400 animate-spin" />
                <h4 className="text-xs font-semibold text-slate-200">Executing Compiler Pipeline...</h4>
                <p className="text-xs text-slate-400">Lexing &bull; Parsing &bull; Type Checking &bull; IR Gen &bull; Optimizing &bull; NeuroVM</p>
              </div>
            ) : unifiedDiagnostics.length > 0 ? (
              <div className="space-y-2 animate-in fade-in duration-150">
                <div className="flex items-center justify-between text-[11px] text-slate-400 pb-1 border-b border-slate-800">
                  <span className="font-semibold text-slate-300">Compilation &amp; Runtime Diagnostics</span>
                  <span className="text-rose-400 font-medium">
                    {unifiedDiagnostics.filter(d => d.severity === 'error').length} Error(s)
                    {unifiedDiagnostics.some(d => d.severity === 'warning') && `, ${unifiedDiagnostics.filter(d => d.severity === 'warning').length} Warning(s)`}
                  </span>
                </div>
                {unifiedDiagnostics.map((diag, idx) => {
                  const errorType = getErrorTypeLabel(diag.stage, diag.code, diag.message);
                  const sourceLines = code.split('\n');
                  const problemLine =
                    diag.line !== undefined && diag.line >= 1 && diag.line <= sourceLines.length
                      ? sourceLines[diag.line - 1]
                      : null;

                  return (
                    <div
                      key={`${diag.code}-${idx}`}
                      className={`p-3 rounded-lg border text-xs flex items-start gap-2.5 ${
                        diag.severity === 'error'
                          ? 'bg-rose-500/10 border-rose-500/30'
                          : 'bg-amber-500/10 border-amber-500/30'
                      }`}
                    >
                      <span
                        className={`font-mono font-semibold px-1.5 py-0.5 rounded text-[10px] shrink-0 ${
                          diag.stage === 'runtime'
                            ? 'bg-rose-500/30 text-rose-300 border border-rose-500/40'
                            : diag.stage === 'semantic'
                            ? 'bg-amber-500/30 text-amber-300 border border-amber-500/40'
                            : diag.stage === 'parser'
                            ? 'bg-purple-500/30 text-purple-300 border border-purple-500/40'
                            : diag.stage === 'network'
                            ? 'bg-rose-600/40 text-rose-200 border border-rose-500'
                            : 'bg-rose-500/20 text-rose-400'
                        }`}
                      >
                        {diag.code}
                      </span>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between gap-2 flex-wrap">
                          <div className="flex items-center gap-2 min-w-0">
                            <span className="text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 rounded bg-slate-900/90 text-slate-300 border border-slate-700/80 shrink-0">
                              {errorType}
                            </span>
                            <span className="font-semibold text-slate-200">{diag.message}</span>
                          </div>
                          {diag.line !== undefined && (
                            <span className="font-mono text-slate-400 text-[10px] shrink-0">
                              Line {diag.line}{diag.column !== undefined ? `, Column ${diag.column}` : ''}
                            </span>
                          )}
                        </div>
                        {problemLine !== null && (
                          <pre className="text-[11px] text-rose-200/90 mt-1.5 font-mono bg-slate-950/80 px-2 py-1.5 rounded border border-slate-800 overflow-x-auto">
                            {problemLine}
                          </pre>
                        )}
                        {diag.context && (
                          <p className="text-[11px] text-slate-400 mt-1 font-mono bg-slate-900/60 p-1.5 rounded border border-slate-800">
                            {diag.context}
                          </p>
                        )}
                        {diag.stage !== 'network' && (
                          <div className="mt-2 flex items-center gap-2">
                            <button
                              onClick={() => explainDiagnostic(diag)}
                              disabled={isAILoading && selectedAIDiagnostic?.code === diag.code}
                              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-[11px] font-medium bg-purple-500/15 text-purple-300 border border-purple-500/30 hover:bg-purple-500/25 transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                              {isAILoading && selectedAIDiagnostic?.code === diag.code ? (
                                <>
                                  <Loader2 className="w-3 h-3 animate-spin text-purple-400" />
                                  <span>Analyzing with AI...</span>
                                </>
                              ) : (
                                <>
                                  <Sparkles className="w-3 h-3 text-purple-400" />
                                  <span>Explain with AI</span>
                                </>
                              )}
                            </button>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : executionResult && executionResult.success ? (
              <div className="h-full flex flex-col items-center justify-center text-center py-6 space-y-2">
                <CheckCircle2 className="w-8 h-8 text-emerald-400" />
                <h4 className="text-xs font-semibold text-slate-200">
                  Clean Compilation &amp; Execution
                </h4>
                <p className="text-xs text-slate-400 max-w-md">
                  Zero lexical, syntax, semantic, or runtime diagnostics detected. Program executed successfully.
                </p>
                <div className="pt-2">
                  <button
                    onClick={() => setActiveDiagnosticsTab('output')}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-medium text-emerald-300 bg-emerald-500/10 border border-emerald-500/20 cursor-pointer"
                  >
                    <Terminal className="w-3.5 h-3.5" />
                    <span>View Console Output</span>
                  </button>
                </div>
              </div>
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-center py-6 space-y-2">
                <CheckCircle2 className="w-8 h-8 text-slate-600" />
                <h4 className="text-xs font-semibold text-slate-300">
                  No Active Compilation Diagnostics
                </h4>
                <p className="text-xs text-slate-400 max-w-md">
                  Click &apos;Run&apos; in the top navigation bar to execute source code through the compiler engine.
                </p>
                <div className="pt-2 flex items-center gap-2">
                  <button
                    onClick={triggerCompilation}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-medium text-emerald-300 bg-emerald-500/10 border border-emerald-500/20 hover:bg-emerald-500/20 cursor-pointer"
                  >
                    <Play className="w-3.5 h-3.5" />
                    <span>Run Program</span>
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 2: OUTPUT / CONSOLE */}
        {activeDiagnosticsTab === 'output' && (
          <div>
            {isExecuting ? (
              <div className="h-full flex flex-col items-center justify-center text-center py-8 space-y-3">
                <Loader2 className="w-7 h-7 text-indigo-400 animate-spin" />
                <h4 className="text-xs font-semibold text-slate-200">Executing in NeuroVM...</h4>
              </div>
            ) : executionResult ? (
              <div className="font-mono text-xs text-slate-300 space-y-2 bg-slate-950 p-3 rounded-lg border border-slate-800 animate-in fade-in duration-150">
                {/* Terminal Header Banner */}
                <div className="flex items-center justify-between pb-2 border-b border-slate-800 text-[11px]">
                  <div className="flex items-center gap-2">
                    <span
                      className={`px-2 py-0.5 rounded font-semibold text-[10px] ${
                        executionResult.success
                          ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                          : 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                      }`}
                    >
                      {executionResult.execution_status.toUpperCase()}
                    </span>
                    <span className="text-slate-400">
                      Time: {executionResult.stats.execution_time_ms}ms &bull; Steps: {executionResult.stats.step_count} &bull; Opt: {executionResult.optimization_level}
                    </span>
                  </div>
                  <button
                    onClick={clearOutput}
                    className="p-1 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded transition-colors cursor-pointer"
                    title="Clear terminal output"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>

                {/* Terminal Output Lines */}
                <div className="py-1 space-y-1">
                  {executionResult.program_output && executionResult.program_output.length > 0 ? (
                    executionResult.program_output.map((line, idx) => (
                      <div key={idx} className="text-emerald-300 flex items-start gap-2">
                        <span className="text-slate-600 select-none">&gt;</span>
                        <span className="font-semibold">{line}</span>
                      </div>
                    ))
                  ) : executionResult.execution_status === 'waiting_for_input' ? (
                    <div className="text-cyan-300 italic">
                      Program paused — waiting for user input...
                    </div>
                  ) : executionResult.success ? (
                    <div className="text-slate-500 italic">
                      [Program terminated with return code {executionResult.stats.return_code !== null && executionResult.stats.return_code !== undefined ? executionResult.stats.return_code : '0'} and produced no console output]
                    </div>
                  ) : (
                    <div className="text-rose-400">
                      [Execution halted: {executionResult.execution_status}. Check Diagnostics tab for details.]
                    </div>
                  )}
                </div>

                {/* Interactive Input Prompt (when paused on lo()) */}
                {executionResult.execution_status === 'waiting_for_input' && activeSessionId && (
                  <form
                    onSubmit={async (e) => {
                      e.preventDefault();
                      const val = inputDraft;
                      setInputDraft('');
                      await submitProgramInput(val);
                    }}
                    className="mt-2 p-2.5 rounded-lg bg-indigo-950/50 border border-indigo-500/40 flex flex-col sm:flex-row sm:items-center gap-2"
                  >
                    <div className="flex items-center gap-2 text-indigo-300 text-xs font-semibold shrink-0">
                      <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
                      <span>{waitingInputPrompt || 'Input required:'}</span>
                    </div>
                    <input
                      type="text"
                      autoFocus
                      value={inputDraft}
                      onChange={(e) => setInputDraft(e.target.value)}
                      disabled={isSubmittingInput}
                      placeholder="Type value and press Enter..."
                      className="flex-1 bg-slate-900 text-slate-100 text-xs font-mono px-2.5 py-1.5 rounded border border-slate-700 focus:border-indigo-400 outline-none"
                    />
                    <div className="flex items-center gap-1.5">
                      <button
                        type="submit"
                        disabled={isSubmittingInput}
                        className="px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
                      >
                        {isSubmittingInput ? 'Sending...' : 'Submit'}
                      </button>
                      <button
                        type="button"
                        onClick={cancelProgramExecution}
                        disabled={isSubmittingInput}
                        className="px-2.5 py-1.5 rounded bg-rose-600/20 hover:bg-rose-600/40 text-rose-300 border border-rose-500/30 text-xs font-medium cursor-pointer disabled:opacity-50"
                      >
                        Cancel
                      </button>
                    </div>
                  </form>
                )}

                {/* Terminal Footer */}
                <div className="pt-2 border-t border-slate-800/80 text-[10px] text-slate-500 flex items-center justify-between">
                  <span>Bytecode Instructions: {executionResult.stats.bytecode_instruction_count}</span>
                  <span>Return Code: {executionResult.stats.return_code !== null && executionResult.stats.return_code !== undefined ? executionResult.stats.return_code : '0'}</span>
                </div>
              </div>
            ) : lastExecutionError ? (
              <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-lg text-xs space-y-2">
                <div className="flex items-center gap-1.5 text-rose-400 font-semibold">
                  <XCircle className="w-4 h-4" />
                  <span>Backend Communication Error</span>
                </div>
                <p className="text-slate-300 font-mono text-[11px]">{lastExecutionError}</p>
                <div className="pt-1">
                  <button
                    onClick={triggerCompilation}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs cursor-pointer"
                  >
                    <Play className="w-3 h-3 text-emerald-400" />
                    <span>Retry Request</span>
                  </button>
                </div>
              </div>
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-center py-6 space-y-2">
                <Terminal className="w-8 h-8 text-slate-500" />
                <h4 className="text-xs font-semibold text-slate-200">Terminal Output Idle</h4>
                <p className="text-xs text-slate-400 max-w-md">
                  Program execution output and console prints will appear here after running your code.
                </p>
                <div className="pt-2">
                  <button
                    onClick={triggerCompilation}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-medium text-emerald-300 bg-emerald-500/10 border border-emerald-500/20 hover:bg-emerald-500/20 cursor-pointer"
                  >
                    <Play className="w-3.5 h-3.5" />
                    <span>Run Compilation</span>
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: TOKENS — Real Lexer Output */}
        {activeDiagnosticsTab === 'tokens' && (
          <div className="space-y-2">
            {/* Header Row */}
            <div className="flex items-center justify-between text-[11px] text-slate-400 pb-1 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <span className="font-semibold text-slate-300">Lexer Token Stream</span>
                {isTokensStale && !isTokensLoading && (
                  <span className="text-amber-400 text-[10px] font-medium flex items-center gap-0.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse inline-block" />
                    stale
                  </span>
                )}
              </div>
              <div className="flex items-center gap-2">
                {tokenStats && (
                  <span className="text-slate-500 text-[10px]">
                    {tokenStats.total_lines} line{tokenStats.total_lines !== 1 ? 's' : ''} &bull; {tokenStats.total_characters} chars
                  </span>
                )}
                <span className="text-cyan-400 font-mono">{tokens.length} Tokens</span>
                <Tooltip content="Refresh token stream" position="top">
                  <button
                    onClick={() => refreshTokensAndAST(code)}
                    disabled={isTokensLoading}
                    className="p-0.5 rounded text-slate-400 hover:text-cyan-300 hover:bg-slate-800 transition-colors cursor-pointer disabled:opacity-50"
                  >
                    <RefreshCw className={`w-3 h-3 ${isTokensLoading ? 'animate-spin' : ''}`} />
                  </button>
                </Tooltip>
              </div>
            </div>

            {/* Loading */}
            {isTokensLoading ? (
              <div className="flex items-center justify-center py-8 gap-2">
                <Loader2 className="w-5 h-5 text-cyan-400 animate-spin" />
                <span className="text-xs text-slate-400">Analyzing tokens...</span>
              </div>
            ) : tokens.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-6 text-center space-y-2">
                <Binary className="w-7 h-7 text-cyan-400/60" />
                <p className="text-xs text-slate-400">
                  No tokens yet. Click <span className="text-indigo-400 font-semibold">Run</span> or the refresh button above.
                </p>
              </div>
            ) : (
              /* Real Token Table */
              <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/30">
                <table className="w-full text-left text-xs text-slate-300">
                  <thead className="bg-slate-900 text-slate-500 uppercase text-[9px] tracking-wider sticky top-0">
                    <tr>
                      <th className="py-1.5 px-2 w-8 text-center">#</th>
                      <th className="py-1.5 px-2">Token Type</th>
                      <th className="py-1.5 px-2">Lexeme</th>
                      <th className="py-1.5 px-2 text-center">Line:Col</th>
                      <th className="py-1.5 px-2">Category</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60 font-mono">
                    {tokens.map((tok, i) => (
                      <tr key={i} className="hover:bg-slate-800/40 transition-colors group">
                        <td className="py-1 px-2 text-slate-600 text-center text-[10px]">{i}</td>
                        <td className="py-1 px-2 text-cyan-400 font-semibold text-[10px]">{tok.type}</td>
                        <td className="py-1 px-2 text-white text-[11px]">
                          <span className="bg-slate-800 px-1.5 py-0.5 rounded text-[10px]">&quot;{tok.lexeme}&quot;</span>
                        </td>
                        <td className="py-1 px-2 text-slate-400 text-center text-[10px]">
                          {tok.line}:{tok.column}
                        </td>
                        <td className="py-1 px-2">
                          <span className={`px-1.5 py-0.5 rounded text-[9px] font-medium ${getCategoryStyle(tok.category)}`}>
                            {tok.category}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* TAB 4: SYMBOL TABLE — Real Semantic Symbol Table */}
        {activeDiagnosticsTab === 'symbols' && (
          <div className="space-y-2">
            <div className="flex items-center justify-between text-[11px] text-slate-400 pb-1 border-b border-slate-800">
              <span className="font-semibold text-slate-300">
                Real Symbol Table ({symbolTable?.symbols.length ?? 0} symbols across {symbolTable?.scopes.length ?? 0} scopes)
              </span>
              <button
                onClick={() => refreshSemantics(code)}
                disabled={isSemanticLoading}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] text-slate-300 bg-slate-800 hover:bg-slate-700 cursor-pointer disabled:opacity-50"
              >
                <RefreshCw className={`w-3 h-3 ${isSemanticLoading ? 'animate-spin' : ''}`} />
                <span>Refresh</span>
              </button>
            </div>
            {!symbolTable || symbolTable.symbols.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center py-6 space-y-2">
                <Layers className="w-8 h-8 text-amber-400/60" />
                <p className="text-xs text-slate-400">
                  No symbols resolved yet. Click Run or Refresh to inspect the symbol table.
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/30">
                <table className="w-full text-left text-xs text-slate-300 font-mono">
                  <thead className="bg-slate-900 text-slate-500 uppercase text-[9px] tracking-wider">
                    <tr>
                      <th className="py-1.5 px-2">Name</th>
                      <th className="py-1.5 px-2">Kind</th>
                      <th className="py-1.5 px-2">Type</th>
                      <th className="py-1.5 px-2">Scope</th>
                      <th className="py-1.5 px-2">Line</th>
                      <th className="py-1.5 px-2">Value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {symbolTable.symbols.map((sym, i) => {
                      const runtimeVal = executionResult?.final_memory?.[sym.name];
                      return (
                        <tr key={`${sym.scope_id}-${sym.name}-${i}`} className="hover:bg-slate-800/40">
                          <td className="py-1 px-2 text-indigo-300 font-semibold">{sym.name}</td>
                          <td className="py-1 px-2 text-slate-400">{sym.kind}</td>
                          <td className="py-1 px-2 text-emerald-400">{sym.symbol_type}</td>
                          <td className="py-1 px-2 text-cyan-400">{sym.scope_name}</td>
                          <td className="py-1 px-2 text-slate-500">L{sym.line}</td>
                          <td className="py-1 px-2 text-amber-300">
                            {runtimeVal !== undefined ? JSON.stringify(runtimeVal) : sym.is_initialized ? 'initialized' : '—'}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
