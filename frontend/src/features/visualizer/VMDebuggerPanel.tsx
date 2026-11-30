import React from 'react';
import {
  Play,
  Pause,
  SkipForward,
  SkipBack,
  RotateCcw,
  Bug,
  Terminal,
  Layers,
  Database,
  Code2,
  CircleDot,
  Loader2,
  AlertTriangle,
  CheckCircle2,
} from 'lucide-react';
import { useStudio } from '../../context/StudioContext';

export const VMDebuggerPanel: React.FC = () => {
  const {
    isDebuggerActive,
    isDebuggerLoading,
    isDebuggerPlaying,
    debuggerError,
    debugSnapshots,
    currentDebugStep,
    instructionBreakpoints,
    toggleInstructionBreakpoint,
    startDebugger,
    stopDebugger,
    stepForward,
    stepBackward,
    jumpToStep,
    playDebugger,
    pauseDebugger,
    restartDebugger,
    bytecodeInstructions,
  } = useStudio();

  const currentSnapshot = debugSnapshots[currentDebugStep] || null;
  const currentIp = currentSnapshot?.ip ?? -1;
  const instructions = debugSnapshots[0] ? bytecodeInstructions : [];

  if (!isDebuggerActive) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-8 text-center bg-slate-950/40">
        <div className="w-14 h-14 rounded-2xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center mb-4 text-indigo-400">
          <Bug className="w-7 h-7" />
        </div>
        <h3 className="text-base font-semibold text-slate-200 mb-1">
          NeuroVM Interactive Bytecode Debugger
        </h3>
        <p className="text-xs text-slate-400 max-w-md mb-6 leading-relaxed">
          Step forward and backward instruction-by-instruction with live operand stack visualization,
          active call frame inspection, variable memory tracking, and breakpoint support.
        </p>

        {debuggerError && (
          <div className="mb-4 px-4 py-2.5 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs flex items-center gap-2 max-w-md">
            <AlertTriangle className="w-4 h-4 shrink-0 text-rose-400" />
            <span>{debuggerError}</span>
          </div>
        )}

        <button
          onClick={startDebugger}
          disabled={isDebuggerLoading}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-500 shadow-lg shadow-indigo-600/20 cursor-pointer disabled:opacity-50 transition-all"
        >
          {isDebuggerLoading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Initializing Debugger Session...</span>
            </>
          ) : (
            <>
              <Play className="w-4 h-4 fill-white" />
              <span>Start Debugger Session</span>
            </>
          )}
        </button>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col h-full bg-slate-950/60 overflow-hidden">
      {/* Debugger Control Toolbar */}
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-slate-800 bg-slate-900/80 backdrop-blur-sm">
        {/* Playback Controls */}
        <div className="flex items-center gap-1.5">
          <button
            onClick={stepBackward}
            disabled={currentDebugStep === 0}
            title="Step Backward (Previous Instruction Snapshot)"
            className="p-1.5 rounded-lg text-slate-300 hover:text-white hover:bg-slate-800 disabled:opacity-30 disabled:hover:bg-transparent cursor-pointer transition-colors"
          >
            <SkipBack className="w-4 h-4" />
          </button>

          {isDebuggerPlaying ? (
            <button
              onClick={pauseDebugger}
              title="Pause Execution"
              className="px-2.5 py-1.5 rounded-lg bg-amber-500/20 text-amber-300 hover:bg-amber-500/30 border border-amber-500/30 flex items-center gap-1.5 text-xs font-medium cursor-pointer transition-colors"
            >
              <Pause className="w-3.5 h-3.5 fill-amber-300" />
              <span>Pause</span>
            </button>
          ) : (
            <button
              onClick={playDebugger}
              disabled={currentDebugStep >= debugSnapshots.length - 1}
              title="Play / Resume Execution"
              className="px-2.5 py-1.5 rounded-lg bg-emerald-500/20 text-emerald-300 hover:bg-emerald-500/30 border border-emerald-500/30 flex items-center gap-1.5 text-xs font-medium cursor-pointer disabled:opacity-30 transition-colors"
            >
              <Play className="w-3.5 h-3.5 fill-emerald-300" />
              <span>Resume</span>
            </button>
          )}

          <button
            onClick={stepForward}
            disabled={currentDebugStep >= debugSnapshots.length - 1}
            title="Step Forward (Execute One Instruction)"
            className="p-1.5 rounded-lg text-slate-300 hover:text-white hover:bg-slate-800 disabled:opacity-30 disabled:hover:bg-transparent cursor-pointer transition-colors"
          >
            <SkipForward className="w-4 h-4" />
          </button>

          <button
            onClick={restartDebugger}
            title="Restart to Step 0"
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer transition-colors ml-1"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>

          <div className="h-4 w-px bg-slate-800 mx-2" />

          {/* Step Counter Indicator */}
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono font-medium text-indigo-300 bg-indigo-500/10 px-2 py-0.5 rounded border border-indigo-500/20">
              Step {currentDebugStep} / {Math.max(0, debugSnapshots.length - 1)}
            </span>
            <span className="text-[11px] text-slate-400">
              IP: <span className="font-mono text-cyan-400">{currentIp >= 0 ? currentIp : 'Halted'}</span>
            </span>
            {currentSnapshot?.status === 'completed' && (
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                <CheckCircle2 className="w-3 h-3" /> Halted
              </span>
            )}
            {currentSnapshot?.status === 'runtime_error' && (
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-rose-400 bg-rose-500/10 px-2 py-0.5 rounded border border-rose-500/20">
                <AlertTriangle className="w-3 h-3" /> Runtime Fault
              </span>
            )}
          </div>
        </div>

        {/* Exit Debugger */}
        <button
          onClick={stopDebugger}
          className="text-xs text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 px-2.5 py-1 rounded-lg border border-slate-800 hover:border-rose-500/20 cursor-pointer transition-colors"
        >
          Exit Debugger
        </button>
      </div>

      {/* Main Multi-Pane Visualizer Area */}
      <div className="flex-1 grid grid-cols-12 gap-0 overflow-hidden">
        {/* Pane 1: Bytecode Instructions & IP Pointer (5 cols) */}
        <div className="col-span-5 border-r border-slate-800 flex flex-col bg-slate-900/30 overflow-hidden">
          <div className="flex items-center justify-between px-3 py-2 border-b border-slate-800 bg-slate-900/60">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-300">
              <Code2 className="w-3.5 h-3.5 text-purple-400" />
              <span>Bytecode Instructions</span>
            </div>
            <span className="text-[10px] text-slate-500">Click circle to toggle BP</span>
          </div>

          <div className="flex-1 overflow-y-auto p-1 font-mono text-xs divide-y divide-slate-800/40">
            {instructions.length === 0 ? (
              <div className="p-4 text-center text-slate-500 text-xs">No instructions loaded</div>
            ) : (
              instructions.map((bc, idx) => {
                const isCurrent = idx === currentIp;
                const hasBreakpoint = instructionBreakpoints.has(idx) || instructionBreakpoints.has(bc.index);

                return (
                  <div
                    key={bc.index ?? idx}
                    className={`flex items-center gap-2 px-2.5 py-1.5 transition-colors ${
                      isCurrent
                        ? 'bg-indigo-600/25 border-l-2 border-indigo-400 text-white font-medium'
                        : 'hover:bg-slate-800/40 text-slate-300'
                    }`}
                  >
                    {/* Breakpoint toggle button */}
                    <button
                      onClick={() => toggleInstructionBreakpoint(idx)}
                      title={`Toggle Breakpoint at IP #${idx}`}
                      className="cursor-pointer focus:outline-none"
                    >
                      <CircleDot
                        className={`w-3.5 h-3.5 ${
                          hasBreakpoint
                            ? 'text-rose-500 fill-rose-500'
                            : 'text-slate-700 hover:text-slate-500'
                        }`}
                      />
                    </button>

                    {/* Instruction pointer arrow */}
                    <div className="w-4 text-center font-bold">
                      {isCurrent ? <span className="text-amber-400 text-sm">▶</span> : <span className="text-slate-600 text-[10px]">{idx}</span>}
                    </div>

                    {/* Opcode */}
                    <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-purple-500/10 text-purple-300 border border-purple-500/20">
                      {bc.opcode}
                    </span>

                    {/* Operand */}
                    <span className="text-emerald-400 text-[11px] truncate flex-1">
                      {bc.operand ?? ''}
                    </span>

                    {/* Line Mapping */}
                    {bc.line != null && (
                      <span className="text-[10px] text-slate-500">L{bc.line}</span>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Pane 2: Live Operand Stack (3 cols) */}
        <div className="col-span-3 border-r border-slate-800 flex flex-col bg-slate-900/20 overflow-hidden">
          <div className="flex items-center justify-between px-3 py-2 border-b border-slate-800 bg-slate-900/60">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-300">
              <Layers className="w-3.5 h-3.5 text-cyan-400" />
              <span>Live Operand Stack</span>
            </div>
            <span className="text-[10px] text-cyan-400 font-mono">
              Depth: {currentSnapshot?.stack?.length ?? 0}
            </span>
          </div>

          <div className="flex-1 overflow-y-auto p-3 flex flex-col-reverse gap-1.5">
            {!currentSnapshot || currentSnapshot.stack.length === 0 ? (
              <div className="flex-1 flex flex-col items-center justify-center text-center p-4">
                <span className="text-xs text-slate-600 font-mono italic">[ Empty Stack ]</span>
              </div>
            ) : (
              currentSnapshot.stack.map((val, sIdx) => {
                const isTop = sIdx === currentSnapshot.stack.length - 1;
                return (
                  <div
                    key={sIdx}
                    className={`flex items-center justify-between px-3 py-2 rounded-lg border font-mono text-xs transition-all ${
                      isTop
                        ? 'bg-cyan-500/15 border-cyan-500/30 text-cyan-200 shadow-sm'
                        : 'bg-slate-900/60 border-slate-800 text-slate-300'
                    }`}
                  >
                    <span className="text-slate-500 text-[10px]">[{sIdx}]</span>
                    <span className="font-semibold text-sm">{JSON.stringify(val)}</span>
                    {isTop && (
                      <span className="text-[9px] uppercase tracking-wider font-bold text-cyan-400 bg-cyan-400/10 px-1 rounded">
                        TOP
                      </span>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Pane 3: Memory & Call Frame Inspector (4 cols) */}
        <div className="col-span-4 flex flex-col bg-slate-900/30 overflow-hidden">
          <div className="flex items-center justify-between px-3 py-2 border-b border-slate-800 bg-slate-900/60">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-300">
              <Database className="w-3.5 h-3.5 text-emerald-400" />
              <span>Memory & Call Frames</span>
            </div>
            <span className="text-[10px] text-emerald-400 font-mono">
              Frames: {currentSnapshot?.call_stack?.length ?? 0}
            </span>
          </div>

          <div className="flex-1 overflow-y-auto p-3 space-y-3">
            {/* Active Call Frame */}
            <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800 space-y-1.5">
              <span className="text-[10px] uppercase font-bold tracking-wider text-indigo-400">
                Call Stack ({currentSnapshot?.call_stack?.length ?? 0})
              </span>
              {currentSnapshot?.call_stack?.length ? (
                <div className="space-y-1 font-mono text-xs">
                  {currentSnapshot.call_stack.map((frame, fIdx) => (
                    <div
                      key={fIdx}
                      className="px-2 py-1 rounded bg-slate-950/60 border border-slate-800 flex items-center justify-between text-[11px]"
                    >
                      <span className="text-indigo-300 font-medium">{frame.func_name}()</span>
                      <span className="text-slate-500 text-[10px]">
                        Ret IP: {frame.return_ip != null ? frame.return_ip : '—'}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-[11px] text-slate-600 font-mono italic">No active frames</p>
              )}
            </div>

            {/* Local Variables */}
            <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800 space-y-1.5">
              <span className="text-[10px] uppercase font-bold tracking-wider text-emerald-400">
                Local Variables
              </span>
              {currentSnapshot?.memory?.locals && Object.keys(currentSnapshot.memory.locals).length > 0 ? (
                <div className="space-y-1 font-mono text-xs">
                  {Object.entries(currentSnapshot.memory.locals).map(([k, v]) => (
                    <div
                      key={k}
                      className="px-2 py-1 rounded bg-slate-950/60 border border-slate-800 flex items-center justify-between text-[11px]"
                    >
                      <span className="text-cyan-300">{k}</span>
                      <span className="text-emerald-400 font-semibold">{JSON.stringify(v)}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-[11px] text-slate-600 font-mono italic">No local variables</p>
              )}
            </div>

            {/* Global Variables */}
            <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800 space-y-1.5">
              <span className="text-[10px] uppercase font-bold tracking-wider text-amber-400">
                Global Variables
              </span>
              {currentSnapshot?.memory?.globals && Object.keys(currentSnapshot.memory.globals).length > 0 ? (
                <div className="space-y-1 font-mono text-xs">
                  {Object.entries(currentSnapshot.memory.globals).map(([k, v]) => (
                    <div
                      key={k}
                      className="px-2 py-1 rounded bg-slate-950/60 border border-slate-800 flex items-center justify-between text-[11px]"
                    >
                      <span className="text-cyan-300">{k}</span>
                      <span className="text-amber-300 font-semibold">{JSON.stringify(v)}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-[11px] text-slate-600 font-mono italic">No global variables</p>
              )}
            </div>

            {/* Console Output up to this step */}
            <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800 space-y-1.5">
              <div className="flex items-center gap-1.5 text-[10px] uppercase font-bold tracking-wider text-slate-400">
                <Terminal className="w-3 h-3" />
                <span>Console Output</span>
              </div>
              <div className="p-2 rounded bg-slate-950 font-mono text-[11px] text-slate-300 min-h-[50px] max-h-[100px] overflow-y-auto">
                {currentSnapshot?.output && currentSnapshot.output.length > 0 ? (
                  currentSnapshot.output.map((line, oIdx) => (
                    <div key={oIdx} className="leading-tight text-emerald-400">
                      {line}
                    </div>
                  ))
                ) : (
                  <span className="text-slate-600 italic">No output emitted yet</span>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Execution Timeline Scrubber */}
      <div className="p-3 border-t border-slate-800 bg-slate-900/90 flex flex-col gap-1.5">
        <div className="flex items-center justify-between text-[11px] text-slate-400">
          <span>Execution Sequence Timeline</span>
          <span className="font-mono text-indigo-300">
            Snapshot {currentDebugStep} / {Math.max(0, debugSnapshots.length - 1)}
          </span>
        </div>
        <input
          type="range"
          min={0}
          max={Math.max(0, debugSnapshots.length - 1)}
          value={currentDebugStep}
          onChange={(e) => jumpToStep(Number(e.target.value))}
          className="w-full accent-indigo-500 cursor-pointer h-1.5 bg-slate-800 rounded-lg"
        />
      </div>
    </div>
  );
};
