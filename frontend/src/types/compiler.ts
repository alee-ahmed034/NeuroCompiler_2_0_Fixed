/**
 * NeuroCompiler Compilation and Execution Types
 */

export type OptimizationLevel = 'O0' | 'O1' | 'O2';

export interface TokenItem {
  type: string;
  category: string;
  lexeme: string;
  line: number;
  column: number;
  start_offset: number;
  end_offset: number;
  literal_value?: any;
}

export interface LexerSourceStats {
  total_lines: number;
  total_characters: number;
  non_whitespace_characters: number;
}

export interface LexerAnalyzeResponse {
  success: boolean;
  tokens: TokenItem[];
  token_count: number;
  errors: LexicalDiagnostic[];
  error_count: number;
  source_stats: LexerSourceStats;
}

export interface ASTNodeDict {
  node_type: string;
  line: number;
  column: number;
  start_offset?: number;
  end_offset?: number;
  [key: string]: any;
}

export interface ParserStats {
  total_tokens: number;
  ast_nodes: number;
  declarations_count: number;
}

export interface ParserParseResponse {
  success: boolean;
  ast: ASTNodeDict | null;
  errors: SyntaxDiagnostic[];
  error_count: number;
  statistics: ParserStats;
}

export interface LexicalDiagnostic {
  code: string;
  message: string;
  line?: number;
  column?: number;
  lexeme?: string;
  start_offset?: number;
  end_offset?: number;
  severity: string;
}

export interface SyntaxDiagnostic {
  code: string;
  message: string;
  line?: number;
  column?: number;
  actual_token?: string;
  expected_token?: string;
  severity: string;
}

export interface SemanticDiagnostic {
  code: string;
  message: string;
  line?: number;
  column?: number;
  start_offset?: number;
  end_offset?: number;
  severity: string;
  context?: string;
}

export interface CodegenDiagnostic {
  code: string;
  message: string;
  instruction_id?: number;
  line?: number;
  column?: number;
  severity: string;
  context?: string;
}

export interface RuntimeDiagnostic {
  code: string;
  message: string;
  instruction_index?: number;
  source_ir_id?: number;
  line?: number;
  column?: number;
  severity: string;
  context?: string;
}

export interface BytecodeInstructionItem {
  index: number;
  opcode: string;
  operand?: string | null;
  source_ir_id?: number | null;
  line?: number | null;
  column?: number | null;
  asm: string;
  comment?: string | null;
}

export interface VMTraceStepItem {
  step: number;
  instruction_pointer: number;
  opcode: string;
  operand?: string | null;
  stack_after: any[];
  memory_changes: Record<string, any>;
}

export interface VMStatsItem {
  step_count: number;
  execution_time_ms: number;
  max_stack_depth: number;
  call_frames_created: number;
  return_code?: any;
  bytecode_instruction_count: number;
}

export interface VMPipelineDiagnosticsPayload {
  lexical_errors: LexicalDiagnostic[];
  syntax_errors: SyntaxDiagnostic[];
  semantic_errors: SemanticDiagnostic[];
  codegen_diagnostics: CodegenDiagnostic[];
  runtime_diagnostics: RuntimeDiagnostic[];
}

export interface VMExecuteRequest {
  source_code: string;
  optimization_level?: OptimizationLevel;
  max_steps?: number;
  trace_enabled?: boolean;
  max_trace_steps?: number;
  project_files?: Record<string, string>;
  current_file?: string;
  inputs?: string[];
  interactive?: boolean;
}

export interface VMExecuteResponse {
  success: boolean;
  compilation_success: boolean;
  execution_status: 'completed' | 'waiting_for_input' | 'cancelled' | 'runtime_error' | 'limit_exceeded' | 'compilation_failed';
  session_id?: string | null;
  input_prompt?: string | null;
  program_output: string[];
  output_text: string;
  optimization_level: OptimizationLevel;
  bytecode_instructions: BytecodeInstructionItem[];
  assembly_text: string;
  stats: VMStatsItem;
  diagnostics: VMPipelineDiagnosticsPayload;
  trace: VMTraceStepItem[];
  final_memory: Record<string, any>;
}

// ─── Semantic & Symbol Table Types ───────────────────────────────────────────

export interface SymbolResponseItem {
  name: string;
  symbol_type: string;
  kind: string;
  line: number;
  column: number;
  start_offset: number;
  end_offset: number;
  scope_id: number;
  scope_name: string;
  is_initialized: boolean;
  parameters?: Record<string, any>[] | null;
  return_type?: string | null;
}

export interface ScopeResponseItem {
  scope_id: number;
  name: string;
  parent_id?: number | null;
  symbols: string[];
}

export interface SymbolTableData {
  scopes: ScopeResponseItem[];
  symbols: SymbolResponseItem[];
}

export interface SemanticStats {
  symbols_count: number;
  scopes_count: number;
  syntax_errors_count: number;
  semantic_errors_count: number;
  analysis_time_ms: number;
}

export interface SemanticAnalyzeResponse {
  success: boolean;
  syntax_errors: SyntaxDiagnostic[];
  semantic_errors: SemanticDiagnostic[];
  symbol_table: SymbolTableData;
  stats: SemanticStats;
}

export interface UnifiedDiagnosticItem {
  stage: 'lexer' | 'parser' | 'semantic' | 'codegen' | 'runtime' | 'network';
  code: string;
  message: string;
  line?: number;
  column?: number;
  start_offset?: number;
  end_offset?: number;
  severity: 'error' | 'warning' | 'info';
  context?: string;
}

// ─── IR Types ───────────────────────────────────────────────────────────────

export interface IRInstructionItem {
  id: number;
  opcode: string;
  destination?: string | null;
  operand1?: string | null;
  operand2?: string | null;
  operator?: string | null;
  label?: string | null;
  line?: number | null;
  column?: number | null;
  tac: string;
  metadata: Record<string, any>;
}

export interface IRStats {
  instruction_count: number;
  temporary_count: number;
  label_count: number;
  generation_time_ms: number;
}

export interface IRDiagnostics {
  lexical_errors: LexicalDiagnostic[];
  syntax_errors: SyntaxDiagnostic[];
  semantic_errors: SemanticDiagnostic[];
}

export interface IRGenerateResponse {
  success: boolean;
  instructions: IRInstructionItem[];
  tac_text: string;
  stats: IRStats;
  diagnostics: IRDiagnostics;
}

// ─── Optimization Types ──────────────────────────────────────────────────────

export interface CFGNodeItem {
  id: string;
  block_id: number;
  label: string | null;
  instruction_count: number;
  tac_lines: string[];
  predecessors: number[];
  successors: number[];
}

export interface CFGEdgeItem {
  from_block: string;
  to_block: string;
  edge_type: 'fall_through' | 'jump' | 'branch_taken' | 'branch_not_taken' | string;
  condition_value: string | null;
}

export interface CFGData {
  nodes: CFGNodeItem[];
  edges: CFGEdgeItem[];
  entry_block: string | null;
  exit_blocks: string[];
  total_nodes: number;
  total_edges: number;
  unresolved_targets: string[];
}

export interface OptimizationStats {
  original_instruction_count: number;
  optimized_instruction_count: number;
  instructions_removed: number;
  instructions_transformed: number;
  passes_applied: string[];
  optimization_level: string;
  optimization_time_ms: number;
}

export interface OptimizationResponse {
  success: boolean;
  original_instructions: IRInstructionItem[];
  optimized_instructions: IRInstructionItem[];
  original_tac: string;
  optimized_tac: string;
  cfg_before: CFGData | null;
  cfg_after: CFGData | null;
  stats: OptimizationStats;
  diagnostics: IRDiagnostics;
}

// ─── Codegen Types ───────────────────────────────────────────────────────────

export interface CodegenStats {
  bytecode_instruction_count: number;
  ir_instruction_count: number;
  generation_time_ms: number;
}

export interface CodegenResponse {
  success: boolean;
  optimization_level: string;
  original_tac: string;
  optimized_tac: string;
  bytecode_instructions: BytecodeInstructionItem[];
  assembly_text: string;
  instruction_count: number;
  stats: CodegenStats;
  diagnostics: {
    lexical_errors: LexicalDiagnostic[];
    syntax_errors: SyntaxDiagnostic[];
    semantic_errors: SemanticDiagnostic[];
    codegen_diagnostics: CodegenDiagnostic[];
  };
}

// ─── AI Analysis Types ────────────────────────────────────────────────────────

export interface AIRequestedDiagnostic {
  code: string;
  stage?: 'lexer' | 'parser' | 'semantic' | 'codegen' | 'runtime';
  line?: number;
  column?: number;
}

export interface AIAnalyzeRequest {
  source_code: string;
  diagnostic_references?: string[];
  diagnostics?: AIRequestedDiagnostic[];
  request_type?: 'explanation';
  include_suggested_fix?: boolean;
  allow_offline_fallback?: boolean;
}

export interface AIAnalyzeResponse {
  success: boolean;
  explanation: string;
  why: string;
  suggested_fix: string;
  suggested_code?: string | null;
  confidence: 'low' | 'medium' | 'high';
  diagnostic_references: string[];
  provider?: string;
  is_fallback?: boolean;
}

// ─── VM Debugger Types ────────────────────────────────────────────────────────

export interface VMCallFrameSnapshot {
  func_name: string;
  return_ip: number | null;
  args?: any[];
  locals?: Record<string, any>;
  is_main?: boolean;
}

export interface VMDebugSnapshot {
  step: number;
  ip: number;
  instruction?: BytecodeInstructionItem | null;
  stack: any[];
  memory: {
    globals: Record<string, any>;
    locals: Record<string, any>;
    call_depth: number;
  };
  call_stack: VMCallFrameSnapshot[];
  output: string[];
  status: 'running' | 'completed' | 'runtime_error' | 'limit_exceeded';
  return_code?: any;
  diagnostics: Array<{
    code: string;
    message: string;
    instruction_index?: number;
    line?: number;
    column?: number;
    severity?: string;
    context?: string;
  }>;
}

export interface VMDebugRequest {
  source_code: string;
  optimization_level?: OptimizationLevel;
  max_steps?: number;
  breakpoints?: number[];
  line_breakpoints?: number[];
}

export interface VMDebugResponse {
  success: boolean;
  compilation_success: boolean;
  execution_status: string;
  total_steps: number;
  bytecode_instructions: BytecodeInstructionItem[];
  assembly_text: string;
  snapshots: VMDebugSnapshot[];
  program_output: string[];
  output_text: string;
  diagnostics: {
    lexical_errors?: LexicalDiagnostic[];
    syntax_errors?: SyntaxDiagnostic[];
    semantic_errors?: SemanticDiagnostic[];
    codegen_diagnostics?: CodegenDiagnostic[];
    runtime_diagnostics?: RuntimeDiagnostic[];
  };
  stats: VMStatsItem;
}

// ─── Multi-File Project & Learning Types ─────────────────────────────────────

export interface ProjectSummaryItem {
  id: number;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
  file_count: number;
}

export interface ProjectFileItem {
  id: number;
  project_id: number;
  path: string;
  content: string;
  updated_at: string;
}

export interface ProjectDetailItem {
  id: number;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
  files: ProjectFileItem[];
}

// ─── Dashboard & History Types ───────────────────────────────────────────────

export interface CompilationSessionItem {
  id: number;
  timestamp: string;
  source_code: string;
  optimization_level: string;
  compilation_success: boolean;
  execution_status: string;
  execution_time_ms: number;
  step_count: number;
  program_output: string[];
  output_text: string;
  diagnostic_count: number;
  diagnostics: Array<{
    stage?: string;
    code: string;
    message: string;
    line?: number;
    column?: number;
    severity?: string;
  }>;
}

export interface AIDebugSessionItem {
  id: number;
  timestamp: string;
  source_code: string;
  diagnostic_code: string;
  diagnostic_stage: string;
  diagnostic_message: string;
  diagnostic_line?: number | null;
  diagnostic_column?: number | null;
  explanation: string;
  root_cause: string;
  suggested_fix: string;
  suggested_code?: string | null;
  confidence: string;
  status: 'pending' | 'accepted' | 'rejected' | 'verified' | 'verification_failed';
  applied_at?: string | null;
  verified_at?: string | null;
  verification_passed?: boolean | null;
  verification_diagnostics?: Array<any>;
}

export interface DashboardStats {
  total_compilations: number;
  successful_compilations: number;
  failed_compilations: number;
  success_rate_percent: number;
  total_ai_sessions: number;
  verified_fixes: number;
  rejected_fixes: number;
  fix_acceptance_rate_percent: number;
  recent_compilations: CompilationSessionItem[];
  recent_ai_sessions: AIDebugSessionItem[];
}




