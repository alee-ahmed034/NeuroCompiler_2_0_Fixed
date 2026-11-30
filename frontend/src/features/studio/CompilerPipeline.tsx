import React from 'react';
import { useStudio } from '../../context/StudioContext';
import { COMPILER_PIPELINE_STAGES } from '../../utils/compilerData';
import {
  Code2,
  Binary,
  FileCode2,
  CheckCircle2,
  Cpu,
  Zap,
  FileTerminal,
  ArrowRight,
  Layers,
  Info
} from 'lucide-react';
import { Tooltip } from '../../components/common/Tooltip';
import type { PipelineStage } from '../../types/studio';

export const CompilerPipeline: React.FC = () => {
  const { isPipelineExpanded, setSelectedStage, executionResult, isExecuting } = useStudio();

  if (!isPipelineExpanded) return null;

  const getStageState = (stageId: string) => {
    if (isExecuting) {
      return { status: 'running', label: 'Running...', color: 'text-indigo-400 bg-indigo-500/10 border-indigo-500/30' };
    }

    if (!executionResult) {
      return { status: 'ready', label: 'Ready', color: 'text-slate-400 bg-slate-800' };
    }

    const { diagnostics, compilation_success, success, execution_status } = executionResult;

    if (stageId === 'source') {
      return { status: 'passed', label: 'Validated', color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30' };
    }

    if (stageId === 'lexer') {
      if (diagnostics.lexical_errors && diagnostics.lexical_errors.length > 0) {
        return { status: 'failed', label: 'Error', color: 'text-rose-400 bg-rose-500/10 border-rose-500/30' };
      }
      return { status: 'passed', label: 'Passed', color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30' };
    }

    if (stageId === 'parser') {
      if (diagnostics.lexical_errors && diagnostics.lexical_errors.length > 0) {
        return { status: 'skipped', label: 'Skipped', color: 'text-slate-500 bg-slate-900 border-slate-800' };
      }
      if (diagnostics.syntax_errors && diagnostics.syntax_errors.length > 0) {
        return { status: 'failed', label: 'Error', color: 'text-rose-400 bg-rose-500/10 border-rose-500/30' };
      }
      return { status: 'passed', label: 'Passed', color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30' };
    }

    if (stageId === 'semantic') {
      if ((diagnostics.lexical_errors?.length || 0) > 0 || (diagnostics.syntax_errors?.length || 0) > 0) {
        return { status: 'skipped', label: 'Skipped', color: 'text-slate-500 bg-slate-900 border-slate-800' };
      }
      if (diagnostics.semantic_errors && diagnostics.semantic_errors.length > 0) {
        return { status: 'failed', label: 'Error', color: 'text-rose-400 bg-rose-500/10 border-rose-500/30' };
      }
      return { status: 'passed', label: 'Passed', color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30' };
    }

    if (stageId === 'ir') {
      if (!compilation_success) {
        return { status: 'skipped', label: 'Skipped', color: 'text-slate-500 bg-slate-900 border-slate-800' };
      }
      return { status: 'passed', label: 'Generated', color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30' };
    }

    if (stageId === 'optimization') {
      if (!compilation_success) {
        return { status: 'skipped', label: 'Skipped', color: 'text-slate-500 bg-slate-900 border-slate-800' };
      }
      return { status: 'passed', label: executionResult.optimization_level, color: 'text-indigo-400 bg-indigo-500/10 border-indigo-500/30' };
    }

    if (stageId === 'codegen') {
      if (!compilation_success) {
        return { status: 'skipped', label: 'Skipped', color: 'text-slate-500 bg-slate-900 border-slate-800' };
      }
      if (execution_status === 'runtime_error') {
        return { status: 'failed', label: 'Runtime Fault', color: 'text-rose-400 bg-rose-500/10 border-rose-500/30' };
      }
      if (success) {
        return { status: 'passed', label: 'Executed', color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30' };
      }
      return { status: 'failed', label: 'Error', color: 'text-rose-400 bg-rose-500/10 border-rose-500/30' };
    }

    return { status: 'ready', label: 'Ready', color: 'text-slate-400 bg-slate-800' };
  };

  const getStageIcon = (id: string) => {
    switch (id) {
      case 'source':
        return <Code2 className="w-4 h-4 text-indigo-400" />;
      case 'lexer':
        return <Binary className="w-4 h-4 text-cyan-400" />;
      case 'parser':
        return <FileCode2 className="w-4 h-4 text-purple-400" />;
      case 'semantic':
        return <CheckCircle2 className="w-4 h-4 text-emerald-400" />;
      case 'ir':
        return <Cpu className="w-4 h-4 text-amber-400" />;
      case 'optimization':
        return <Zap className="w-4 h-4 text-pink-400" />;
      case 'codegen':
        return <FileTerminal className="w-4 h-4 text-blue-400" />;
      default:
        return <Layers className="w-4 h-4 text-slate-400" />;
    }
  };

  const handleStageClick = (stage: PipelineStage) => {
    setSelectedStage(stage);
  };

  return (
    <div className="bg-slate-950 border border-slate-800/80 rounded-xl p-3 shadow-lg select-none">
      {/* Header Bar */}
      <div className="flex items-center justify-between pb-2 mb-2.5 border-b border-slate-800/60">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-indigo-400" />
          <span className="text-xs font-semibold text-slate-200">
            NeuroLang Compiler Pipeline
          </span>
          <span className="text-[10px] bg-slate-800 text-slate-400 px-2 py-0.5 rounded-full font-medium">
            7 Stages &bull; Click to Inspect
          </span>
        </div>
        <span className="text-[11px] text-slate-500 hidden sm:inline flex items-center gap-1">
          <Info className="w-3 h-3 text-slate-500" />
          {isExecuting
            ? 'Pipeline executing...'
            : executionResult
            ? executionResult.success
              ? 'All 7 stages passed'
              : 'Pipeline halted on diagnostic'
            : 'All 7 stages operational'}
        </span>
      </div>

      {/* Connected Horizontal Flow of Nodes */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
        {COMPILER_PIPELINE_STAGES.map((stage, idx) => {
          const isFirst = idx === 0;
          return (
            <div key={stage.id} className="relative flex items-center">
              <Tooltip
                content={`Stage ${stage.stepNumber}: ${stage.name} — Click to inspect architecture`}
                position="top"
              >
                <div
                  onClick={() => handleStageClick(stage)}
                  className={`w-full group p-2.5 rounded-lg border transition-all duration-150 cursor-pointer text-left flex flex-col justify-between ${
                    isFirst
                      ? 'bg-indigo-950/30 border-indigo-500/40 hover:border-indigo-400 hover:bg-indigo-900/30 shadow-sm shadow-indigo-500/10'
                      : 'bg-slate-900/80 border-slate-800/90 hover:border-slate-700 hover:bg-slate-900'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <div className="flex items-center gap-1.5">
                      <div className="p-1 rounded bg-slate-800/80 border border-slate-700/60 group-hover:scale-105 transition-transform">
                        {getStageIcon(stage.id)}
                      </div>
                      <span className="text-[11px] font-semibold text-slate-200 group-hover:text-indigo-300 transition-colors truncate">
                        {stage.shortName}
                      </span>
                    </div>
                    <span className="text-[10px] font-mono text-slate-500">
                      #{stage.stepNumber}
                    </span>
                  </div>

                  <p className="text-[10px] text-slate-400 leading-tight line-clamp-1 mt-0.5">
                    {stage.description}
                  </p>

                  <div className="mt-2 pt-1.5 border-t border-slate-800/60 flex items-center justify-between">
                    {(() => {
                      const st = getStageState(stage.id);
                      return (
                        <span className={`text-[9px] font-medium px-1.5 py-0.5 rounded border ${st.color}`}>
                          {st.label}
                        </span>
                      );
                    })()}
                    <span className="text-[9px] text-slate-500 group-hover:text-indigo-400 transition-colors">
                      Details &rarr;
                    </span>
                  </div>
                </div>
              </Tooltip>

              {/* Connected arrow for larger screens */}
              {idx < COMPILER_PIPELINE_STAGES.length - 1 && (
                <div className="hidden lg:block absolute -right-2 z-10 pointer-events-none opacity-40">
                  <ArrowRight className="w-3 h-3 text-slate-500" />
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
