import React, { useState, useMemo, useCallback } from 'react';
import {
  ReactFlow,
  Controls,
  Background,
  BackgroundVariant,
  MarkerType,
  useNodesState,
  useEdgesState,
  type Node,
  type Edge,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import {
  GitBranch,
  Binary,
  Layers,
  Cpu,
  Loader2,
  RefreshCw,
  AlertCircle,
  Code2,
  Network,
  Bug,
  CheckCircle2,
  XCircle,
  ChevronRight,
  ChevronDown,
  ShieldCheck,
  ArrowRight,
  Clock,
} from 'lucide-react';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useStudio } from '../../context/StudioContext';
import { compilerService } from '../../services/compiler';
import type { CFGEdgeItem, CFGNodeItem, OptimizationResponse } from '../../types/compiler';
import { VMDebuggerPanel } from './VMDebuggerPanel';

type VisualizerTab = 'ast' | 'tokens' | 'ir' | 'cfg' | 'bytecode' | 'debugger' | 'symbols';

// Category tag colors matching DiagnosticsPanel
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

// ============================================================
// Interactive Collapsible AST Tree Explorer
// ============================================================
const AST_META_KEYS = new Set(['node_type', 'line', 'column', 'start_offset', 'end_offset']);

function getASTChildren(node: any): { label: string; child: any }[] {
  if (!node || typeof node !== 'object') return [];
  const children: { label: string; child: any }[] = [];
  for (const [k, v] of Object.entries(node)) {
    if (AST_META_KEYS.has(k) || v === null || v === undefined) continue;
    if (Array.isArray(v)) {
      v.forEach((item, idx) => {
        if (item && typeof item === 'object' && item.node_type) {
          children.push({ label: `${k}[${idx}]`, child: item });
        }
      });
    } else if (typeof v === 'object' && (v as any).node_type) {
      children.push({ label: k, child: v });
    }
  }
  return children;
}

function getASTSummary(node: any): string {
  if (!node || typeof node !== 'object') return '';
  const parts: string[] = [];
  for (const k of ['name', 'callee', 'operator', 'value', 'var_type', 'return_type', 'module_name']) {
    if (node[k] !== undefined && node[k] !== null && typeof node[k] !== 'object') {
      parts.push(`${k}=${JSON.stringify(node[k])}`);
    }
  }
  return parts.join(' · ');
}

interface ASTTreeNodeProps {
  node: any;
  label?: string;
  depth?: number;
  expandAllSignal: number;
  collapseAllSignal: number;
  selectedLine: number | null;
  onSelectLine: (line: number | null) => void;
}

const ASTTreeNode: React.FC<ASTTreeNodeProps> = ({
  node,
  label,
  depth = 0,
  expandAllSignal,
  collapseAllSignal,
  selectedLine,
  onSelectLine,
}) => {
  const [expanded, setExpanded] = useState<boolean>(depth < 2);
  const children = useMemo(() => getASTChildren(node), [node]);
  const summary = useMemo(() => getASTSummary(node), [node]);

  React.useEffect(() => {
    if (expandAllSignal > 0) setExpanded(true);
  }, [expandAllSignal]);

  React.useEffect(() => {
    if (collapseAllSignal > 0) setExpanded(depth === 0);
  }, [collapseAllSignal, depth]);

  const isSelected = selectedLine !== null && node?.line === selectedLine;

  return (
    <div className="select-none">
      <div
        onClick={() => {
          if (node?.line) onSelectLine(node.line);
          if (children.length > 0) setExpanded((prev) => !prev);
        }}
        className={`flex items-center gap-1.5 px-2 py-1 rounded-md cursor-pointer transition-colors font-mono text-xs ${
          isSelected
            ? 'bg-indigo-600/25 border border-indigo-500/40 text-white'
            : 'hover:bg-slate-800/60 text-slate-300'
        }`}
        style={{ paddingLeft: `${depth * 16 + 8}px` }}
      >
        {children.length > 0 ? (
          expanded ? (
            <ChevronDown className="w-3.5 h-3.5 text-slate-400 shrink-0" />
          ) : (
            <ChevronRight className="w-3.5 h-3.5 text-slate-400 shrink-0" />
          )
        ) : (
          <span className="w-3.5 h-3.5 inline-block shrink-0" />
        )}
        {label && <span className="text-[10px] text-slate-500">{label}:</span>}
        <span className="text-indigo-300 font-semibold">{node?.node_type || 'Node'}</span>
        {summary && <span className="text-emerald-300/90 text-[11px] truncate">{summary}</span>}
        {node?.line > 0 && (
          <span className="ml-auto text-[10px] text-slate-500 shrink-0">
            L{node.line}:{node.column}
          </span>
        )}
      </div>
      {expanded && children.length > 0 && (
        <div>
          {children.map((c, idx) => (
            <ASTTreeNode
              key={`${c.label}-${idx}`}
              node={c.child}
              label={c.label}
              depth={depth + 1}
              expandAllSignal={expandAllSignal}
              collapseAllSignal={collapseAllSignal}
              selectedLine={selectedLine}
              onSelectLine={onSelectLine}
            />
          ))}
        </div>
      )}
    </div>
  );
};

// ============================================================
// AST React Flow inner component — recomputes when astRoot changes
// ============================================================
interface ASTFlowProps {
  astRoot: any;
  isStale: boolean;
  isLoading: boolean;
  onRefreshClick: () => void;
}

const ASTFlow: React.FC<ASTFlowProps> = ({ astRoot, isStale, isLoading, onRefreshClick }) => {
  const { code, refreshTokensAndAST } = useStudio();

  const { nodes: initialNodes, edges: initialEdges } = useMemo(() => {
    return compilerService.convertASTToReactFlow(astRoot);
  }, [astRoot]);

  const [nodes, setNodes, onNodesChange] = useNodesState<Node>(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>(initialEdges);

  // Keep nodes/edges in sync when astRoot changes
  React.useEffect(() => {
    setNodes(initialNodes);
    setEdges(initialEdges);
  }, [initialNodes, initialEdges, setNodes, setEdges]);

  if (isLoading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-3 text-center">
        <Loader2 className="w-8 h-8 text-indigo-400 animate-spin" />
        <p className="text-xs text-slate-400">Parsing AST from source...</p>
      </div>
    );
  }

  if (!astRoot || initialNodes.length === 0) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-3 text-center p-8">
        <GitBranch className="w-10 h-10 text-indigo-400/40" />
        <h4 className="text-sm font-semibold text-slate-300">No AST Available</h4>
        <p className="text-xs text-slate-400 max-w-xs">
          Run your code or click Refresh to parse the current source code into an Abstract Syntax Tree.
        </p>
        <button
          onClick={() => refreshTokensAndAST(code)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-indigo-300 bg-indigo-500/10 border border-indigo-500/20 hover:bg-indigo-500/20 cursor-pointer transition-colors"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Parse Now</span>
        </button>
      </div>
    );
  }

  return (
    <div className="flex-1 w-full relative">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        fitView
        fitViewOptions={{ padding: 0.2, maxZoom: 1.5 }}
        minZoom={0.1}
        maxZoom={2.5}
        className="bg-slate-950"
      >
        <Background color="#1e293b" gap={20} size={1} variant={BackgroundVariant.Dots} />
        <Controls className="bg-slate-900 border border-slate-700 text-slate-300 fill-slate-300 rounded-lg overflow-hidden shadow-xl" />
      </ReactFlow>
      {isStale && (
        <div className="absolute top-2 left-1/2 -translate-x-1/2 z-10">
          <button
            onClick={onRefreshClick}
            className="flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] bg-amber-500/20 border border-amber-500/30 text-amber-300 hover:bg-amber-500/30 cursor-pointer transition-colors"
          >
            <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
            AST is stale — click to refresh
          </button>
        </div>
      )}
    </div>
  );
};

interface CFGFlowProps {
  result: OptimizationResponse | null;
  isStale: boolean;
  isLoading: boolean;
  onRefreshClick: () => void;
}

type CFGFlowNodeData = {
  label: React.ReactNode;
};

const CFGFlow: React.FC<CFGFlowProps> = ({ result, isStale, isLoading, onRefreshClick }) => {
  const [version, setVersion] = useState<'original' | 'optimized'>('original');
  const originalCFG = result?.cfg_before ?? null;
  const optimizedCFG = result?.cfg_after ?? null;
  const hasBothVersions = originalCFG !== null && optimizedCFG !== null;
  const cfg = version === 'original' ? originalCFG : optimizedCFG;

  const isCFGIdentical = useMemo(() => {
    if (!originalCFG || !optimizedCFG) return false;
    if (originalCFG.total_nodes !== optimizedCFG.total_nodes) return false;
    if (originalCFG.total_edges !== optimizedCFG.total_edges) return false;
    return (
      JSON.stringify(originalCFG.nodes) === JSON.stringify(optimizedCFG.nodes) &&
      JSON.stringify(originalCFG.edges) === JSON.stringify(optimizedCFG.edges)
    );
  }, [originalCFG, optimizedCFG]);

  const { initialNodes, initialEdges } = useMemo(() => {
    if (!cfg) return { initialNodes: [], initialEdges: [] };

    const depths = new Map<string, number>();
    const outgoing = new Map<string, string[]>();
    for (const node of cfg.nodes) outgoing.set(node.id, []);
    for (const edge of cfg.edges) outgoing.get(edge.from_block)?.push(edge.to_block);

    if (cfg.entry_block && outgoing.has(cfg.entry_block)) {
      depths.set(cfg.entry_block, 0);
      const queue = [cfg.entry_block];
      for (let index = 0; index < queue.length; index += 1) {
        const source = queue[index];
        const depth = depths.get(source) ?? 0;
        for (const target of outgoing.get(source) ?? []) {
          if (!depths.has(target)) {
            depths.set(target, depth + 1);
            queue.push(target);
          }
        }
      }
    }

    const maxDepth = Math.max(0, ...depths.values());
    const byDepth = new Map<number, CFGNodeItem[]>();
    for (const node of cfg.nodes) {
      const depth = depths.get(node.id) ?? maxDepth + 1;
      const row = byDepth.get(depth) ?? [];
      row.push(node);
      byDepth.set(depth, row);
    }

    const positions = new Map<string, { x: number; y: number }>();
    for (const [depth, row] of byDepth) {
      row.sort((left, right) => left.block_id - right.block_id);
      row.forEach((node, index) => {
        positions.set(node.id, {
          x: (index - (row.length - 1) / 2) * 360,
          y: depth * 260,
        });
      });
    }

    const initialNodes: Node<CFGFlowNodeData>[] = cfg.nodes.map((block) => {
      const isEntry = block.id === cfg.entry_block;
      const isExit = cfg.exit_blocks.includes(block.id);
      return {
        id: block.id,
        type: 'default',
        position: positions.get(block.id) ?? { x: 0, y: 0 },
        data: {
          label: (
            <div className="text-left select-none">
              <div className="flex items-center justify-between gap-2 mb-2 pb-1.5 border-b border-slate-800">
                <span className="font-bold text-indigo-300 text-xs tracking-wide">
                  Basic Block {block.id}
                </span>
                <span className="flex items-center gap-1">
                  {isEntry && (
                    <span className="text-[9px] font-bold text-emerald-400 bg-emerald-500/10 px-1.5 py-0.5 rounded border border-emerald-500/30">
                      ENTRY
                    </span>
                  )}
                  {isExit && (
                    <span className="text-[9px] font-bold text-rose-400 bg-rose-500/10 px-1.5 py-0.5 rounded border border-rose-500/30">
                      EXIT
                    </span>
                  )}
                </span>
              </div>
              {block.label && (
                <div className="mb-1.5 text-[10px] font-mono text-cyan-300 bg-cyan-950/40 px-1.5 py-0.5 rounded border border-cyan-800/40">
                  Label: {block.label}
                </div>
              )}
              <div className="mb-2 text-[10px] text-slate-400 flex items-center justify-between">
                <span>{block.instruction_count} instruction{block.instruction_count === 1 ? '' : 's'}</span>
                <span className="text-slate-500 font-mono text-[9px]">
                  {block.predecessors?.length > 0 && `in:${block.predecessors.length}`}
                  {block.predecessors?.length > 0 && block.successors?.length > 0 && ' · '}
                  {block.successors?.length > 0 && `out:${block.successors.length}`}
                </span>
              </div>
              <div className="max-h-56 overflow-y-auto border-t border-slate-800 pt-1.5 font-mono text-[10px] leading-5 text-slate-200 space-y-0.5">
                {block.tac_lines.map((line, index) => (
                  <div key={`${block.id}-${index}`} className="whitespace-pre-wrap px-1.5 py-0.5 rounded bg-slate-900/60 text-slate-300 hover:bg-slate-800/60 transition-colors">
                    {line}
                  </div>
                ))}
              </div>
            </div>
          ),
        },
        style: {
          width: 290,
          padding: 12,
          borderRadius: 10,
          border: `1px solid ${isEntry ? '#10b981' : isExit ? '#f43f5e' : '#334155'}`,
          background: '#0f172a',
          color: '#e2e8f0',
          boxShadow: isEntry
            ? '0 8px 24px -4px rgba(16, 185, 129, 0.25)'
            : '0 8px 24px -4px rgba(0, 0, 0, 0.4)',
        },
      };
    });

    const colorForEdge = (edge: CFGEdgeItem) => {
      if (edge.edge_type === 'branch_taken') return '#f59e0b';
      if (edge.edge_type === 'branch_not_taken') return '#38bdf8';
      if (edge.edge_type === 'jump') return '#a855f7';
      return '#64748b';
    };

    const initialEdges: Edge[] = cfg.edges.map((edge, index) => {
      const color = colorForEdge(edge);
      const edgeType = edge.edge_type.replace(/_/g, ' ');
      const label = edge.condition_value
        ? `${edgeType} (${edge.condition_value})`
        : edgeType;
      return {
        id: `${edge.from_block}-${edge.to_block}-${index}`,
        source: edge.from_block,
        target: edge.to_block,
        type: 'smoothstep',
        label,
        markerEnd: { type: MarkerType.ArrowClosed, color },
        style: { stroke: color, strokeWidth: 2 },
        labelStyle: { fill: '#cbd5e1', fontSize: 10, fontWeight: 600 },
        labelBgStyle: { fill: '#0f172a', fillOpacity: 0.95, rx: 4, ry: 4 },
      };
    });

    return { initialNodes, initialEdges };
  }, [cfg]);

  const [nodes, setNodes, onNodesChange] = useNodesState<Node<CFGFlowNodeData>>(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>(initialEdges);

  React.useEffect(() => {
    setNodes(initialNodes);
    setEdges(initialEdges);
  }, [initialNodes, initialEdges, setNodes, setEdges]);

  if (isLoading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-3 text-center">
        <Loader2 className="w-8 h-8 text-amber-400 animate-spin" />
        <p className="text-xs text-slate-400">Building Control Flow Graph from compiler output...</p>
      </div>
    );
  }

  if (result && !result.success) {
    const messages = [
      ...result.diagnostics.lexical_errors,
      ...result.diagnostics.syntax_errors,
      ...result.diagnostics.semantic_errors,
    ].map((diagnostic) => diagnostic.message);
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-3 text-center p-8">
        <AlertCircle className="w-10 h-10 text-rose-400/60" />
        <h4 className="text-sm font-semibold text-slate-300">CFG unavailable</h4>
        <p className="text-xs text-slate-400 max-w-lg">
          The backend could not generate a Control Flow Graph because the source code contains compilation errors.
        </p>
        {messages.slice(0, 3).map((message, index) => (
          <p key={`${index}-${message}`} className="text-xs text-rose-300 max-w-lg font-mono bg-rose-950/40 px-3 py-1.5 rounded border border-rose-900/40">{message}</p>
        ))}
      </div>
    );
  }

  if (!result || !cfg) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-3 text-center p-8">
        <Network className="w-10 h-10 text-indigo-400/40" />
        <h4 className="text-sm font-semibold text-slate-300">No CFG Available</h4>
        <p className="text-xs text-slate-400 max-w-sm">
          Compile your code or click Generate CFG to construct the basic block graph.
        </p>
        <button
          onClick={onRefreshClick}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-indigo-300 bg-indigo-500/10 border border-indigo-500/20 hover:bg-indigo-500/20 cursor-pointer transition-colors"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Generate CFG</span>
        </button>
      </div>
    );
  }

  if (cfg.nodes.length === 0) {
    return (
      <div className="flex-1 flex items-center justify-center p-8 text-xs text-slate-400">
        The backend returned an empty CFG for this program.
      </div>
    );
  }

  return (
    <div className="flex-1 min-h-0 flex flex-col relative">
      {/* CFG Controls Header */}
      <div className="flex items-center justify-between gap-3 px-4 py-2 border-b border-slate-800 bg-slate-900/70 shrink-0">
        <div className="flex items-center gap-3 flex-wrap">
          {hasBothVersions ? (
            <div className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-950 p-1">
              {(['original', 'optimized'] as const).map((item) => (
                <button
                  key={item}
                  onClick={() => setVersion(item)}
                  className={`px-2.5 py-1 rounded text-[11px] font-medium transition-colors cursor-pointer ${
                    version === item ? 'bg-indigo-600 text-white font-semibold shadow-sm' : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {item === 'original' ? 'Original CFG' : 'Optimized CFG'}
                </button>
              ))}
            </div>
          ) : (
            <span className="text-[11px] font-semibold text-indigo-300">
              {cfg === originalCFG ? 'Original CFG' : 'Optimized CFG'}
            </span>
          )}

          <div className="flex items-center gap-2 text-[11px] text-slate-400">
            <span className="font-mono text-cyan-400 font-semibold">{cfg.total_nodes}</span> blocks
            <span>·</span>
            <span className="font-mono text-amber-400 font-semibold">{cfg.total_edges}</span> edges
            {cfg.entry_block && (
              <>
                <span>·</span>
                <span>Entry: <span className="font-mono text-emerald-400 font-semibold">{cfg.entry_block}</span></span>
              </>
            )}
            {cfg.exit_blocks.length > 0 && (
              <>
                <span>·</span>
                <span>Exits: <span className="font-mono text-rose-400">{cfg.exit_blocks.join(', ')}</span></span>
              </>
            )}
          </div>

          {version === 'optimized' && hasBothVersions && (
            isCFGIdentical ? (
              <span className="text-[10px] text-slate-400 bg-slate-800/80 px-2 py-0.5 rounded border border-slate-700">
                Structure identical to unoptimized CFG (no block restructuring required)
              </span>
            ) : (
              <span className="text-[10px] text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                Structure changed: {originalCFG?.total_nodes} → {optimizedCFG?.total_nodes} blocks ({result.stats.instructions_removed} eliminated)
              </span>
            )
          )}
        </div>

        <div className="flex items-center gap-2">
          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
            Opt: {result.stats.optimization_level}
          </span>
          <button
            onClick={onRefreshClick}
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-medium text-slate-300 bg-slate-800 border border-slate-700 hover:bg-slate-700 cursor-pointer transition-colors"
          >
            <RefreshCw className="w-3 h-3" />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* ReactFlow Interactive Canvas */}
      <div className="flex-1 min-h-0 relative">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          fitView
          fitViewOptions={{ padding: 0.25, maxZoom: 1.25 }}
          minZoom={0.1}
          maxZoom={2.5}
          className="bg-slate-950"
        >
          <Background color="#1e293b" gap={20} size={1} variant={BackgroundVariant.Dots} />
          <Controls className="bg-slate-900 border border-slate-700 text-slate-300 fill-slate-300 rounded-lg overflow-hidden shadow-xl" />
        </ReactFlow>

        {isStale && (
          <div className="absolute top-3 left-1/2 -translate-x-1/2 z-10">
            <button
              onClick={onRefreshClick}
              className="flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] bg-amber-500/20 border border-amber-500/30 text-amber-300 hover:bg-amber-500/30 cursor-pointer transition-colors shadow-lg backdrop-blur-sm"
            >
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
              CFG is stale — click to refresh
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

// ============================================================
// Main Visualizer Page
// ============================================================
export const VisualizerPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<VisualizerTab>('ast');
  const [astViewMode, setAstViewMode] = useState<'explorer' | 'graph'>('explorer');
  const [expandAllSignal, setExpandAllSignal] = useState<number>(0);
  const [collapseAllSignal, setCollapseAllSignal] = useState<number>(0);
  const [selectedAstLine, setSelectedAstLine] = useState<number | null>(null);

  const {
    tokens,
    tokenStats,
    lexerErrors,
    isTokensLoading,
    isTokensStale,
    astRoot,
    parserStats,
    syntaxErrors,
    isASTLoading,
    isASTStale,
    refreshTokensAndAST,
    symbolTable,
    semanticErrors,
    semanticStats,
    isSemanticLoading,
    isSemanticStale,
    refreshSemantics,
    irInstructions,
    irStats,
    isIRLoading,
    isIRStale,
    optimizationResult,
    isOptimizationLoading,
    isOptimizationStale,
    bytecodeInstructions,
    bytecodeStats,
    assemblyText,
    isBytecodeLoading,
    isBytecodeStale,
    refreshIRAndBytecode,
    executionResult,
    code,
  } = useStudio();

  const handleRefresh = useCallback(() => {
    refreshTokensAndAST(code);
    refreshSemantics(code);
    refreshIRAndBytecode(code);
  }, [refreshTokensAndAST, refreshSemantics, refreshIRAndBytecode, code]);

  const handleIRRefresh = useCallback(() => {
    refreshIRAndBytecode(code);
  }, [refreshIRAndBytecode, code]);

  const isAnyLoading =
    isTokensLoading || isASTLoading || isSemanticLoading || isIRLoading || isOptimizationLoading || isBytecodeLoading;

  const pipelineStages = useMemo(() => {
    const lexFailed = lexerErrors.length > 0;
    const parseFailed = syntaxErrors.length > 0;
    const semFailed = semanticErrors.length > 0;
    const execFailed = executionResult ? !executionResult.success : false;
    return [
      { id: 'tokens' as VisualizerTab, label: 'Lexer', status: isTokensLoading ? 'loading' : lexFailed ? 'failed' : tokens.length > 0 ? 'passed' : 'pending' },
      { id: 'ast' as VisualizerTab, label: 'Parser & AST', status: isASTLoading ? 'loading' : lexFailed ? 'blocked' : parseFailed ? 'failed' : astRoot ? 'passed' : 'pending' },
      { id: 'symbols' as VisualizerTab, label: 'Semantic & Symbols', status: isSemanticLoading ? 'loading' : (lexFailed || parseFailed) ? 'blocked' : semFailed ? 'failed' : symbolTable ? 'passed' : 'pending' },
      { id: 'ir' as VisualizerTab, label: 'IR / TAC', status: isIRLoading ? 'loading' : (lexFailed || parseFailed || semFailed) ? 'blocked' : irInstructions.length > 0 ? 'passed' : 'pending' },
      { id: 'debugger' as VisualizerTab, label: 'Execution', status: execFailed ? 'failed' : executionResult?.success ? 'passed' : 'pending' },
    ];
  }, [lexerErrors, syntaxErrors, semanticErrors, executionResult, isTokensLoading, isASTLoading, isSemanticLoading, isIRLoading, tokens.length, astRoot, symbolTable, irInstructions.length]);

  return (
    <div className="h-full flex flex-col p-4 space-y-4 overflow-hidden">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-xl bg-slate-900 border border-slate-800 shrink-0 shadow-lg">
        <div>
          <div className="flex items-center gap-2">
            <GitBranch className="w-5 h-5 text-indigo-400" />
            <h2 className="text-base font-bold text-white tracking-tight">
              Interactive Compiler Visualizer Studio
            </h2>
            <StatusBadge status="Live" variant="info" />
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Real compiler internals: Abstract Syntax Trees, Token Streams, IR/TAC, Control Flow Graphs, and Bytecode from your source code.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {/* Global Refresh Button */}
          <button
            onClick={handleRefresh}
            disabled={isAnyLoading}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-slate-300 bg-slate-800 border border-slate-700 hover:bg-slate-700 cursor-pointer disabled:opacity-50 transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isAnyLoading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>

          {/* View Switcher Tabs */}
          <div className="flex items-center gap-1 bg-slate-950 p-1 rounded-lg border border-slate-800">
            <button
              onClick={() => setActiveTab('ast')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer ${
                activeTab === 'ast'
                  ? 'bg-indigo-600 text-white font-semibold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <GitBranch className="w-3.5 h-3.5" />
              <span>AST Tree</span>
              {parserStats && parserStats.ast_nodes > 0 && (
                <span className="text-[9px] opacity-75 ml-0.5">{parserStats.ast_nodes}</span>
              )}
            </button>

            <button
              onClick={() => setActiveTab('tokens')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer ${
                activeTab === 'tokens'
                  ? 'bg-indigo-600 text-white font-semibold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Binary className="w-3.5 h-3.5" />
              <span>Tokens</span>
              {tokens.length > 0 && (
                <span className="text-[9px] opacity-75 ml-0.5">{tokens.length}</span>
              )}
            </button>

            <button
              onClick={() => setActiveTab('ir')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer ${
                activeTab === 'ir'
                  ? 'bg-indigo-600 text-white font-semibold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Cpu className="w-3.5 h-3.5" />
              <span>IR / TAC</span>
              {irInstructions.length > 0 && (
                <span className="text-[9px] opacity-75 ml-0.5">{irInstructions.length}</span>
              )}
            </button>

            <button
              onClick={() => setActiveTab('cfg')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer ${
                activeTab === 'cfg'
                  ? 'bg-indigo-600 text-white font-semibold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Network className="w-3.5 h-3.5" />
              <span>CFG</span>
              {optimizationResult?.cfg_before && optimizationResult.cfg_before.total_nodes > 0 && (
                <span className="text-[9px] opacity-75 ml-0.5">
                  {optimizationResult.cfg_before.total_nodes}
                </span>
              )}
            </button>

            <button
              onClick={() => setActiveTab('bytecode')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer ${
                activeTab === 'bytecode'
                  ? 'bg-indigo-600 text-white font-semibold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Code2 className="w-3.5 h-3.5" />
              <span>Bytecode</span>
              {bytecodeInstructions.length > 0 && (
                <span className="text-[9px] opacity-75 ml-0.5">{bytecodeInstructions.length}</span>
              )}
            </button>

            <button
              onClick={() => setActiveTab('debugger')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer ${
                activeTab === 'debugger'
                  ? 'bg-indigo-600 text-white font-semibold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Bug className="w-3.5 h-3.5 text-rose-400" />
              <span>VM Debugger</span>
            </button>

            <button
              onClick={() => setActiveTab('symbols')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer ${
                activeTab === 'symbols'
                  ? 'bg-indigo-600 text-white font-semibold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Layers className="w-3.5 h-3.5" />
              <span>Semantics &amp; Symbols</span>
              {symbolTable && symbolTable.symbols.length > 0 && (
                <span className="text-[9px] opacity-75 ml-0.5">{symbolTable.symbols.length}</span>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Compilation Pipeline Status Bar */}
      <div className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-900/70 border border-slate-800 overflow-x-auto shrink-0">
        <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500 mr-1 shrink-0">
          Pipeline:
        </span>
        {pipelineStages.map((st, idx) => (
          <React.Fragment key={st.id}>
            <button
              onClick={() => setActiveTab(st.id)}
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-medium border transition-all cursor-pointer shrink-0 ${
                st.status === 'passed'
                  ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300 hover:bg-emerald-500/20'
                  : st.status === 'failed'
                  ? 'bg-rose-500/10 border-rose-500/30 text-rose-300 hover:bg-rose-500/20'
                  : st.status === 'loading'
                  ? 'bg-indigo-500/10 border-indigo-500/30 text-indigo-300'
                  : 'bg-slate-950/60 border-slate-800 text-slate-400 hover:text-slate-200'
              }`}
            >
              {st.status === 'passed' && <CheckCircle2 className="w-3 h-3 text-emerald-400" />}
              {st.status === 'failed' && <XCircle className="w-3 h-3 text-rose-400" />}
              {st.status === 'loading' && <Loader2 className="w-3 h-3 animate-spin text-indigo-400" />}
              {(st.status === 'pending' || st.status === 'blocked') && <Clock className="w-3 h-3 text-slate-500" />}
              <span>{st.label}</span>
            </button>
            {idx < pipelineStages.length - 1 && (
              <ArrowRight className="w-3 h-3 text-slate-600 shrink-0" />
            )}
          </React.Fragment>
        ))}
      </div>

      {/* Main Canvas Area */}
      <div className="flex-1 bg-slate-950 border border-slate-800 rounded-xl overflow-hidden shadow-xl relative flex flex-col">
        {/* Info bar */}
        <div className="h-8 bg-slate-900/90 border-b border-slate-800 px-4 flex items-center justify-between text-xs text-slate-400 shrink-0">
          <span className="flex items-center gap-1.5 text-indigo-300 font-medium text-[11px]">
            {activeTab === 'ast' && (
              <>
                <GitBranch className="w-3.5 h-3.5 text-indigo-400" />
                {astRoot
                  ? `Real AST — ${parserStats?.ast_nodes ?? 0} nodes · ${parserStats?.declarations_count ?? 0} declaration(s)`
                  : 'AST — Run code or click Refresh'}
              </>
            )}
            {activeTab === 'tokens' && (
              <>
                <Binary className="w-3.5 h-3.5 text-cyan-400" />
                {tokens.length > 0
                  ? `${tokens.length} tokens from lexer · ${tokenStats?.total_lines ?? 0} line(s)`
                  : 'Token Stream — Run code or click Refresh'}
              </>
            )}
            {activeTab === 'ir' && (
              <>
                <Cpu className="w-3.5 h-3.5 text-amber-400" />
                {irInstructions.length > 0
                  ? `Three-Address Code (TAC) — ${irStats?.instruction_count ?? irInstructions.length} instructions · ${irStats?.temporary_count ?? 0} temps · ${irStats?.label_count ?? 0} labels`
                  : 'Three-Address Code (TAC) — Run code or click Refresh IR'}
              </>
            )}
            {activeTab === 'cfg' && (
              <>
                <Network className="w-3.5 h-3.5 text-emerald-400" />
                {optimizationResult?.cfg_before
                  ? `Control Flow Graph — ${optimizationResult.cfg_before.total_nodes} basic blocks · ${optimizationResult.cfg_before.total_edges} edges (entry: ${optimizationResult.cfg_before.entry_block ?? 'B1'})`
                  : 'Control Flow Graph — Run code or click Refresh CFG'}
              </>
            )}
            {activeTab === 'bytecode' && (
              <>
                <Code2 className="w-3.5 h-3.5 text-purple-400" />
                {bytecodeInstructions.length > 0
                  ? `NeuroVM Bytecode — ${bytecodeStats?.bytecode_instruction_count ?? bytecodeInstructions.length} instructions · from ${bytecodeStats?.ir_instruction_count ?? '?'} IR ops`
                  : 'Bytecode — Run code or click Refresh IR'}
              </>
            )}
            {activeTab === 'debugger' && (
              <>
                <Bug className="w-3.5 h-3.5 text-rose-400" />
                Interactive NeuroVM Bytecode Debugger & Reversible State Inspector
              </>
            )}
            {activeTab === 'symbols' && (
              <>
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                {symbolTable
                  ? `Real Semantic Analysis & Symbol Table — ${symbolTable.symbols.length} symbol(s) · ${symbolTable.scopes.length} scope(s)`
                  : 'Semantic Analysis & Symbol Table — Run code or click Refresh'}
              </>
            )}
          </span>
          {(isTokensStale && activeTab === 'tokens') && (
            <span className="text-[11px] text-amber-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse inline-block" />
              Stale — click Refresh
            </span>
          )}
          {(isASTStale && activeTab === 'ast') && (
            <span className="text-[11px] text-amber-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse inline-block" />
              Stale — click Refresh
            </span>
          )}
          {(isIRStale && activeTab === 'ir') && (
            <span className="text-[11px] text-amber-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse inline-block" />
              Stale — click Refresh IR
            </span>
          )}
          {(isOptimizationStale && activeTab === 'cfg') && (
            <span className="text-[11px] text-amber-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse inline-block" />
              Stale — click Refresh CFG
            </span>
          )}
          {(isBytecodeStale && activeTab === 'bytecode') && (
            <span className="text-[11px] text-amber-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse inline-block" />
              Stale — click Refresh IR
            </span>
          )}
        </div>

        {/* Tab 1: Parser & Interactive AST Explorer / ReactFlow Graph */}
        {activeTab === 'ast' && (
          <div className="flex-1 flex flex-col min-h-0 overflow-hidden">
            {/* Syntax Errors Banner (if parser failed) */}
            {syntaxErrors.length > 0 && (
              <div className="p-3 bg-rose-500/10 border-b border-rose-500/30 space-y-1.5 shrink-0 max-h-36 overflow-y-auto">
                <div className="flex items-center gap-2 text-xs font-semibold text-rose-400">
                  <XCircle className="w-4 h-4" />
                  <span>Parser Syntax Errors ({syntaxErrors.length})</span>
                </div>
                {syntaxErrors.map((se, idx) => (
                  <div key={idx} className="text-[11px] font-mono text-rose-200 bg-slate-950/70 px-2.5 py-1.5 rounded border border-rose-500/20 flex items-center justify-between gap-2">
                    <span>
                      <strong className="text-rose-400">[{se.code}]</strong> {se.message}
                    </span>
                    <span className="text-slate-400 shrink-0">L{se.line}:{se.column}</span>
                  </div>
                ))}
              </div>
            )}

            {/* AST View Controls */}
            <div className="px-4 py-2 border-b border-slate-800 bg-slate-900/40 flex items-center justify-between gap-2 shrink-0">
              <div className="flex items-center gap-1 bg-slate-950 p-0.5 rounded-lg border border-slate-800 text-[11px]">
                <button
                  onClick={() => setAstViewMode('explorer')}
                  className={`px-2.5 py-1 rounded font-medium cursor-pointer transition-colors ${
                    astViewMode === 'explorer' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
                  }`}
                >
                  Collapsible Tree Explorer
                </button>
                <button
                  onClick={() => setAstViewMode('graph')}
                  className={`px-2.5 py-1 rounded font-medium cursor-pointer transition-colors ${
                    astViewMode === 'graph' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
                  }`}
                >
                  Visual Node Graph
                </button>
              </div>
              {astViewMode === 'explorer' && astRoot && (
                <div className="flex items-center gap-1.5 text-[11px]">
                  <button
                    onClick={() => setExpandAllSignal((s) => s + 1)}
                    className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 cursor-pointer"
                  >
                    Expand All
                  </button>
                  <button
                    onClick={() => setCollapseAllSignal((s) => s + 1)}
                    className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 cursor-pointer"
                  >
                    Collapse All
                  </button>
                </div>
              )}
            </div>

            {astViewMode === 'graph' ? (
              <ASTFlow
                astRoot={astRoot}
                isStale={isASTStale}
                isLoading={isASTLoading}
                onRefreshClick={handleRefresh}
              />
            ) : (
              <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 min-h-0 overflow-hidden">
                <div className="lg:col-span-7 p-3 overflow-y-auto border-r border-slate-800">
                  {isASTLoading ? (
                    <div className="flex items-center justify-center py-12 gap-2">
                      <Loader2 className="w-6 h-6 text-indigo-400 animate-spin" />
                      <span className="text-xs text-slate-400">Parsing AST...</span>
                    </div>
                  ) : !astRoot ? (
                    <div className="flex flex-col items-center justify-center py-12 gap-2 text-center">
                      <GitBranch className="w-9 h-9 text-indigo-400/40" />
                      <p className="text-xs text-slate-400">No AST available. Fix any syntax errors or click Refresh.</p>
                    </div>
                  ) : (
                    <ASTTreeNode
                      node={astRoot}
                      expandAllSignal={expandAllSignal}
                      collapseAllSignal={collapseAllSignal}
                      selectedLine={selectedAstLine}
                      onSelectLine={setSelectedAstLine}
                    />
                  )}
                </div>
                <div className="lg:col-span-5 p-3 overflow-y-auto bg-slate-900/20">
                  <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500 mb-2">
                    Source Location Inspector {selectedAstLine ? `(Line ${selectedAstLine} highlighted)` : '(Click an AST node)'}
                  </div>
                  <div className="font-mono text-[11px] bg-slate-950 rounded-lg border border-slate-800 p-2 space-y-0.5">
                    {code.split('\n').map((lineText, idx) => {
                      const lineNum = idx + 1;
                      const isHi = selectedAstLine === lineNum;
                      return (
                        <div
                          key={lineNum}
                          className={`flex gap-2 px-1.5 py-0.5 rounded ${
                            isHi ? 'bg-indigo-600/30 text-white border-l-2 border-indigo-400' : 'text-slate-400'
                          }`}
                        >
                          <span className="w-6 text-right text-slate-600 select-none shrink-0">{lineNum}</span>
                          <span className="whitespace-pre-wrap break-all">{lineText || ' '}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Tab 2: Real Token Stream Table */}
        {activeTab === 'tokens' && (
          <div className="flex-1 p-4 overflow-y-auto space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Lexical Token Inspection Stream
              </h3>
              <div className="flex items-center gap-3">
                {tokenStats && (
                  <span className="text-xs text-slate-500">
                    {tokenStats.total_lines} lines &bull; {tokenStats.total_characters} chars
                  </span>
                )}
                <span className="text-xs text-cyan-400 font-mono">{tokens.length} Tokens</span>
              </div>
            </div>

            {/* Lexical Errors Banner */}
            {lexerErrors.length > 0 && (
              <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 space-y-1.5">
                <div className="flex items-center gap-2 text-xs font-semibold text-rose-400">
                  <XCircle className="w-4 h-4" />
                  <span>Lexical Errors ({lexerErrors.length})</span>
                </div>
                {lexerErrors.map((le, i) => (
                  <div key={i} className="text-[11px] font-mono text-rose-200 flex items-center justify-between">
                    <span><strong className="text-rose-400">[{le.code}]</strong> {le.message}</span>
                    <span className="text-slate-400">L{le.line}:{le.column}</span>
                  </div>
                ))}
              </div>
            )}

            {isTokensLoading ? (
              <div className="flex items-center justify-center py-12 gap-2">
                <Loader2 className="w-6 h-6 text-cyan-400 animate-spin" />
                <span className="text-xs text-slate-400">Tokenizing source code...</span>
              </div>
            ) : tokens.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12 gap-3 text-center">
                <Binary className="w-10 h-10 text-cyan-400/40" />
                <h4 className="text-sm font-semibold text-slate-300">No Tokens Yet</h4>
                <p className="text-xs text-slate-400 max-w-sm">
                  Run your code or click the Refresh button to analyze the token stream.
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/40">
                <table className="w-full text-left text-xs text-slate-300">
                  <thead className="bg-slate-900 text-slate-400 uppercase text-[10px] tracking-wider sticky top-0">
                    <tr>
                      <th className="py-2 px-3 w-10 text-center">#</th>
                      <th className="py-2 px-4">Token Type</th>
                      <th className="py-2 px-4">Lexeme</th>
                      <th className="py-2 px-4 text-center">Line:Col</th>
                      <th className="py-2 px-4">Category</th>
                      <th className="py-2 px-4 hidden md:table-cell">Offset</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800 font-mono text-xs">
                    {tokens.map((tok, idx) => (
                      <tr key={idx} className="hover:bg-slate-900/60 transition-colors">
                        <td className="py-2 px-3 text-slate-600 text-center text-[10px]">{idx}</td>
                        <td className="py-2 px-4 text-cyan-400 font-semibold text-[11px]">{tok.type}</td>
                        <td className="py-2 px-4 text-white">
                          <span className="bg-slate-800/80 px-1.5 py-0.5 rounded text-[11px]">&quot;{tok.lexeme}&quot;</span>
                        </td>
                        <td className="py-2 px-4 text-slate-400 text-center text-[11px]">
                          {tok.line}:{tok.column}
                        </td>
                        <td className="py-2 px-4">
                          <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${getCategoryStyle(tok.category)}`}>
                            {tok.category}
                          </span>
                        </td>
                        <td className="py-2 px-4 text-slate-500 text-[10px] hidden md:table-cell">
                          {tok.start_offset}–{tok.end_offset}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* Tab 3: Real IR / TAC Table */}
        {activeTab === 'ir' && (
          <div className="flex-1 min-h-0 flex flex-col p-4 space-y-3 overflow-y-auto">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Three-Address Code (TAC) — Intermediate Representation
              </h3>
              <div className="flex items-center gap-3">
                {irStats && (
                  <span className="text-xs text-slate-500">
                    {irStats.temporary_count} temps · {irStats.label_count} labels · {irStats.generation_time_ms}ms
                  </span>
                )}
                <span className="text-xs text-amber-400 font-mono">{irInstructions.length} Instructions</span>
                <button
                  onClick={() => setActiveTab('cfg')}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-medium text-emerald-300 bg-emerald-500/10 border border-emerald-500/20 hover:bg-emerald-500/20 cursor-pointer transition-colors"
                >
                  <Network className="w-3 h-3" />
                  <span>View Graph</span>
                </button>
                <button
                  onClick={handleIRRefresh}
                  disabled={isIRLoading}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-medium text-slate-300 bg-slate-800 border border-slate-700 hover:bg-slate-700 cursor-pointer disabled:opacity-50 transition-colors"
                >
                  <RefreshCw className={`w-3 h-3 ${isIRLoading ? 'animate-spin' : ''}`} />
                  <span>Refresh IR</span>
                </button>
              </div>
            </div>

            {isIRLoading ? (
              <div className="flex items-center justify-center py-12 gap-2">
                <Loader2 className="w-6 h-6 text-amber-400 animate-spin" />
                <span className="text-xs text-slate-400">Generating IR from source...</span>
              </div>
            ) : irInstructions.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12 gap-3 text-center">
                <Cpu className="w-10 h-10 text-amber-400/40" />
                <h4 className="text-sm font-semibold text-slate-300">No IR Available</h4>
                <p className="text-xs text-slate-400 max-w-sm">
                  Run your code or click Refresh IR to generate Three-Address Code.
                </p>
                <button
                  onClick={handleIRRefresh}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-amber-300 bg-amber-500/10 border border-amber-500/20 hover:bg-amber-500/20 cursor-pointer transition-colors"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                  <span>Generate Now</span>
                </button>
              </div>
            ) : (
              <div className="space-y-2">
                {isIRStale && (
                  <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-amber-500/5 border border-amber-500/20 text-[11px] text-amber-300">
                    <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse inline-block" />
                    IR is stale — source code changed. Click Refresh IR to update.
                  </div>
                )}
                <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/40">
                  <table className="w-full text-left text-xs text-slate-300">
                    <thead className="bg-slate-900 text-slate-400 uppercase text-[10px] tracking-wider sticky top-0">
                      <tr>
                        <th className="py-2 px-3 w-10 text-center">#</th>
                        <th className="py-2 px-3">Opcode</th>
                        <th className="py-2 px-3">TAC</th>
                        <th className="py-2 px-3 hidden md:table-cell">Dest</th>
                        <th className="py-2 px-3 hidden md:table-cell">Op1</th>
                        <th className="py-2 px-3 hidden md:table-cell">Op2 / Operator</th>
                        <th className="py-2 px-3 hidden lg:table-cell text-center">Line</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800 font-mono text-xs">
                      {irInstructions.map((instr) => (
                        <tr key={instr.id} className="hover:bg-slate-900/60 transition-colors">
                          <td className="py-1.5 px-3 text-slate-600 text-center text-[10px]">{instr.id}</td>
                          <td className="py-1.5 px-3">
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-amber-500/10 text-amber-300 border border-amber-500/20">
                              {instr.opcode}
                            </span>
                          </td>
                          <td className="py-1.5 px-3 text-slate-200 text-[11px]">{instr.tac}</td>
                          <td className="py-1.5 px-3 text-emerald-400 hidden md:table-cell text-[11px]">
                            {instr.destination ?? '—'}
                          </td>
                          <td className="py-1.5 px-3 text-cyan-400 hidden md:table-cell text-[11px]">
                            {instr.operand1 ?? '—'}
                          </td>
                          <td className="py-1.5 px-3 text-cyan-400 hidden md:table-cell text-[11px]">
                            {instr.operand2 ?? (instr.operator ?? '—')}
                          </td>
                          <td className="py-1.5 px-3 text-slate-500 text-center hidden lg:table-cell text-[10px]">
                            {instr.line ?? '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Tab 4: Real Control Flow Graph (CFG) */}
        {activeTab === 'cfg' && (
          <CFGFlow
            result={optimizationResult}
            isStale={isOptimizationStale}
            isLoading={isOptimizationLoading}
            onRefreshClick={handleIRRefresh}
          />
        )}

        {/* Tab 4: Real NeuroVM Bytecode */}
        {activeTab === 'bytecode' && (
          <div className="flex-1 p-4 overflow-y-auto space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                NeuroVM Stack-Based Bytecode
              </h3>
              <div className="flex items-center gap-3">
                {bytecodeStats && (
                  <span className="text-xs text-slate-500">
                    {bytecodeStats.ir_instruction_count} IR → {bytecodeStats.bytecode_instruction_count} bc · {bytecodeStats.generation_time_ms}ms
                  </span>
                )}
                <span className="text-xs text-purple-400 font-mono">{bytecodeInstructions.length} Instructions</span>
                <button
                  onClick={handleIRRefresh}
                  disabled={isBytecodeLoading}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-medium text-slate-300 bg-slate-800 border border-slate-700 hover:bg-slate-700 cursor-pointer disabled:opacity-50 transition-colors"
                >
                  <RefreshCw className={`w-3 h-3 ${isBytecodeLoading ? 'animate-spin' : ''}`} />
                  <span>Refresh</span>
                </button>
              </div>
            </div>

            {isBytecodeLoading ? (
              <div className="flex items-center justify-center py-12 gap-2">
                <Loader2 className="w-6 h-6 text-purple-400 animate-spin" />
                <span className="text-xs text-slate-400">Generating bytecode...</span>
              </div>
            ) : bytecodeInstructions.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12 gap-3 text-center">
                <Code2 className="w-10 h-10 text-purple-400/40" />
                <h4 className="text-sm font-semibold text-slate-300">No Bytecode Available</h4>
                <p className="text-xs text-slate-400 max-w-sm">
                  Run your code or click Refresh to generate NeuroVM bytecode.
                </p>
                <button
                  onClick={handleIRRefresh}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-purple-300 bg-purple-500/10 border border-purple-500/20 hover:bg-purple-500/20 cursor-pointer transition-colors"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                  <span>Generate Now</span>
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                {isBytecodeStale && (
                  <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-amber-500/5 border border-amber-500/20 text-[11px] text-amber-300">
                    <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse inline-block" />
                    Bytecode is stale — source code changed. Click Refresh to update.
                  </div>
                )}
                <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/40">
                  <table className="w-full text-left text-xs text-slate-300">
                    <thead className="bg-slate-900 text-slate-400 uppercase text-[10px] tracking-wider sticky top-0">
                      <tr>
                        <th className="py-2 px-3 w-10 text-center">Idx</th>
                        <th className="py-2 px-3">Opcode</th>
                        <th className="py-2 px-3">Operand</th>
                        <th className="py-2 px-3">Assembly</th>
                        <th className="py-2 px-3 hidden md:table-cell">Comment</th>
                        <th className="py-2 px-3 hidden lg:table-cell text-center">IR Ref</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800 font-mono text-xs">
                      {bytecodeInstructions.map((bc) => (
                        <tr key={bc.index} className="hover:bg-slate-900/60 transition-colors">
                          <td className="py-1.5 px-3 text-slate-600 text-center text-[10px]">{bc.index}</td>
                          <td className="py-1.5 px-3">
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-purple-500/10 text-purple-300 border border-purple-500/20">
                              {bc.opcode}
                            </span>
                          </td>
                          <td className="py-1.5 px-3 text-emerald-400 text-[11px]">{bc.operand ?? '—'}</td>
                          <td className="py-1.5 px-3 text-slate-200 text-[11px]">{bc.asm}</td>
                          <td className="py-1.5 px-3 text-slate-500 hidden md:table-cell text-[10px]">
                            {bc.comment ?? '—'}
                          </td>
                          <td className="py-1.5 px-3 text-slate-600 text-center hidden lg:table-cell text-[10px]">
                            {bc.source_ir_id != null ? `IR#${bc.source_ir_id}` : '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {assemblyText && (
                  <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800 space-y-1">
                    <span className="text-[10px] font-semibold text-purple-400 uppercase tracking-wider">Assembly Text</span>
                    <pre className="font-mono text-[11px] text-slate-300 whitespace-pre-wrap leading-relaxed max-h-48 overflow-y-auto">
                      {assemblyText}
                    </pre>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Tab 6: Interactive VM Debugger */}
        {activeTab === 'debugger' && (
          <VMDebuggerPanel />
        )}

        {/* Tab 7: Real Semantic Analysis & Hierarchical Symbol Table */}
        {activeTab === 'symbols' && (
          <div className="flex-1 p-5 overflow-y-auto space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Semantic Analysis &amp; Scoped Symbol Table
                </h3>
                {semanticStats && (
                  <p className="text-[11px] text-slate-400 mt-0.5">
                    {semanticStats.symbols_count} symbol(s) · {semanticStats.scopes_count} scope(s) · {semanticStats.semantic_errors_count} semantic error(s) · {semanticStats.analysis_time_ms}ms
                  </p>
                )}
              </div>
              <button
                onClick={() => refreshSemantics(code)}
                disabled={isSemanticLoading}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium text-slate-300 bg-slate-800 border border-slate-700 hover:bg-slate-700 cursor-pointer disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${isSemanticLoading ? 'animate-spin' : ''}`} />
                <span>Refresh Semantics</span>
              </button>
            </div>

            {isSemanticStale && (
              <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs text-amber-300">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
                Source code changed — click Refresh Semantics to update.
              </div>
            )}

            {/* Semantic Diagnostics */}
            {semanticErrors.length > 0 ? (
              <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-2">
                <div className="flex items-center gap-2 text-xs font-semibold text-rose-400">
                  <XCircle className="w-4 h-4" />
                  <span>Semantic Errors Detected ({semanticErrors.length})</span>
                </div>
                {semanticErrors.map((se, i) => (
                  <div key={i} className="p-2 rounded-lg bg-slate-950/70 border border-rose-500/20 text-xs font-mono flex items-center justify-between gap-2">
                    <div>
                      <span className="text-rose-400 font-bold mr-2">[{se.code}]</span>
                      <span className="text-slate-200">{se.message}</span>
                    </div>
                    <span className="text-slate-400 shrink-0">L{se.line}:{se.column}</span>
                  </div>
                ))}
              </div>
            ) : symbolTable ? (
              <div className="p-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center gap-2 text-xs text-emerald-300">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>All scopes, types, variable declarations, and imports verified with 0 semantic errors.</span>
              </div>
            ) : null}

            {isSemanticLoading ? (
              <div className="flex items-center justify-center py-12 gap-2">
                <Loader2 className="w-6 h-6 text-emerald-400 animate-spin" />
                <span className="text-xs text-slate-400">Running semantic analysis...</span>
              </div>
            ) : !symbolTable || symbolTable.scopes.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-12 gap-3 text-center">
                <Layers className="w-10 h-10 text-emerald-400/40" />
                <h4 className="text-sm font-semibold text-slate-300">No Symbol Table Available</h4>
                <p className="text-xs text-slate-400 max-w-sm">
                  Run your code or fix any lexical/syntax errors, then click Refresh Semantics.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {symbolTable.scopes.map((scope) => {
                  const scopeSymbols = symbolTable.symbols.filter((sym) => sym.scope_id === scope.scope_id);
                  return (
                    <div key={scope.scope_id} className="p-4 rounded-xl bg-slate-900/70 border border-slate-800 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-cyan-400 font-mono">
                          Scope {scope.scope_id}: {scope.name}
                          {scope.parent_id !== null && scope.parent_id !== undefined ? ` (parent: #${scope.parent_id})` : ' (root)'}
                        </span>
                        <span className="text-[10px] text-slate-400 font-mono">
                          {scopeSymbols.length} symbol(s)
                        </span>
                      </div>
                      {scopeSymbols.length === 0 ? (
                        <p className="text-xs text-slate-500 italic">No symbols declared in this scope.</p>
                      ) : (
                        <div className="overflow-x-auto">
                          <table className="w-full text-left text-xs font-mono text-slate-300">
                            <thead className="bg-slate-950 text-slate-500 text-[10px]">
                              <tr>
                                <th className="p-2">Name</th>
                                <th className="p-2">Kind</th>
                                <th className="p-2">Data Type</th>
                                <th className="p-2">Location</th>
                                <th className="p-2">Details / Runtime Value</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-800/60">
                              {scopeSymbols.map((sym, idx) => {
                                const runtimeVal =
                                  scope.scope_id === 0 ? executionResult?.final_memory?.[sym.name] : undefined;
                                return (
                                  <tr key={`${sym.name}-${idx}`} className="hover:bg-slate-800/40">
                                    <td className="p-2 text-indigo-300 font-semibold">{sym.name}</td>
                                    <td className="p-2 text-slate-300">{sym.kind}</td>
                                    <td className="p-2 text-emerald-400">{sym.symbol_type}</td>
                                    <td className="p-2 text-slate-400">L{sym.line}:{sym.column}</td>
                                    <td className="p-2 text-amber-300">
                                      {sym.kind === 'function'
                                        ? `(${(sym.parameters || []).map((p: any) => `${p.name}: ${p.type || 'any'}`).join(', ')}) -> ${sym.return_type || 'khaali'}`
                                        : runtimeVal !== undefined
                                        ? JSON.stringify(runtimeVal)
                                        : sym.is_initialized
                                        ? 'initialized'
                                        : 'uninitialized'}
                                    </td>
                                  </tr>
                                );
                              })}
                            </tbody>
                          </table>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
