import React, { createContext, useContext, useState, useCallback, useMemo, useEffect } from 'react';
import type {
  PageId,
  PipelineStage,
  EditorSettings,
  ToastNotification,
  DiagnosticsTabId
} from '../types/studio';
import type {
  OptimizationLevel,
  VMExecuteResponse,
  UnifiedDiagnosticItem,
  TokenItem,
  LexerSourceStats,
  LexicalDiagnostic,
  ASTNodeDict,
  ParserStats,
  SyntaxDiagnostic,
  SemanticDiagnostic,
  SymbolTableData,
  SemanticStats,
  IRInstructionItem,
  IRStats,
  OptimizationResponse,
  BytecodeInstructionItem,
  CodegenStats,
  AIAnalyzeResponse,
  VMDebugSnapshot,
  VMDebugResponse,
  ProjectSummaryItem,
} from '../types/compiler';
import { CODE_SAMPLES } from '../utils/compilerData';
import { compilerService } from '../services/compiler';

interface StudioContextType {
  // Navigation
  activePage: PageId;
  setActivePage: (page: PageId) => void;
  isSidebarCollapsed: boolean;
  toggleSidebar: () => void;

  // Code Editor State
  code: string;
  setCode: (code: string) => void;
  activeSampleId: string;
  loadSample: (sampleId: string) => void;
  resetCode: () => void;
  isDirty: boolean;
  activeFilename: string;
  setActiveFilename: (filename: string) => void;

  // Multi-File Project & Editor Tabs
  projects: ProjectSummaryItem[];
  activeProjectId: number | null;
  activeProjectName: string;
  projectFiles: Record<string, string>;
  openTabs: string[];
  dirtyFiles: Record<string, boolean>;
  openFile: (path: string) => void;
  closeTab: (path: string) => void;
  closeOtherTabs: (path: string) => void;
  closeAllTabs: () => void;
  createNewFile: (path: string, initialContent?: string) => Promise<void>;
  renameFile: (oldPath: string, newPath: string) => Promise<void>;
  deleteFile: (path: string) => Promise<void>;
  saveAllFiles: () => Promise<void>;
  selectProject: (projectId: number) => Promise<void>;
  createNewProject: (name: string, description?: string) => Promise<void>;
  isExplorerOpen: boolean;
  toggleExplorer: () => void;

  // Editor Settings
  editorSettings: EditorSettings;
  updateEditorSettings: (settings: Partial<EditorSettings>) => void;

  // Real Compiler Execution State
  optimizationLevel: OptimizationLevel;
  setOptimizationLevel: (level: OptimizationLevel) => void;
  isExecuting: boolean;
  executionResult: VMExecuteResponse | null;
  unifiedDiagnostics: UnifiedDiagnosticItem[];
  lastExecutionError: string | null;
  clearOutput: () => void;

  // Interactive Input Session State (lo())
  activeSessionId: string | null;
  waitingInputPrompt: string | null;
  isSubmittingInput: boolean;
  submitProgramInput: (value: string) => Promise<void>;
  cancelProgramExecution: () => Promise<void>;

  // Lexer Tokens State
  tokens: TokenItem[];
  tokenStats: LexerSourceStats | null;
  lexerErrors: LexicalDiagnostic[];
  isTokensLoading: boolean;
  isTokensStale: boolean;

  // AST State
  astRoot: ASTNodeDict | null;
  parserStats: ParserStats | null;
  syntaxErrors: SyntaxDiagnostic[];
  isASTLoading: boolean;
  isASTStale: boolean;

  // Explicit refresh action for Tokens & AST
  refreshTokensAndAST: (targetCode?: string) => Promise<void>;

  // Semantic Analysis & Real Symbol Table State
  symbolTable: SymbolTableData | null;
  semanticErrors: SemanticDiagnostic[];
  semanticStats: SemanticStats | null;
  isSemanticLoading: boolean;
  isSemanticStale: boolean;
  refreshSemantics: (targetCode?: string) => Promise<void>;

  // IR State
  irInstructions: IRInstructionItem[];
  irStats: IRStats | null;
  isIRLoading: boolean;
  isIRStale: boolean;

  // Optimization State
  optimizationResult: OptimizationResponse | null;
  isOptimizationLoading: boolean;
  isOptimizationStale: boolean;

  // Bytecode State
  bytecodeInstructions: BytecodeInstructionItem[];
  bytecodeStats: CodegenStats | null;
  assemblyText: string;
  isBytecodeLoading: boolean;
  isBytecodeStale: boolean;

  // VM Interactive Debugger State
  debugSession: VMDebugResponse | null;
  debugSnapshots: VMDebugSnapshot[];
  currentDebugStep: number;
  isDebuggerActive: boolean;
  isDebuggerPlaying: boolean;
  isDebuggerLoading: boolean;
  debuggerError: string | null;
  instructionBreakpoints: Set<number>;
  lineBreakpoints: Set<number>;
  toggleInstructionBreakpoint: (ip: number) => void;
  toggleLineBreakpoint: (line: number) => void;
  startDebugger: () => Promise<void>;
  stopDebugger: () => void;
  stepForward: () => void;
  stepBackward: () => void;
  jumpToStep: (stepIndex: number) => void;
  playDebugger: () => void;
  pauseDebugger: () => void;
  restartDebugger: () => void;

  // Explicit refresh for IR / Optimization / Bytecode
  refreshIRAndBytecode: (targetCode?: string) => Promise<void>;

  // AI Diagnostic Analysis & Fix Application State
  selectedAIDiagnostic: UnifiedDiagnosticItem | null;
  setSelectedAIDiagnostic: (diag: UnifiedDiagnosticItem | null) => void;
  aiAnalysisResult: AIAnalyzeResponse | null;
  isAILoading: boolean;
  aiError: string | null;
  isAIStale: boolean;
  explainDiagnostic: (diagnostic: UnifiedDiagnosticItem) => Promise<void>;
  applySuggestedFix: () => void;
  clearAIAnalysis: () => void;

  // Panels & Workspace
  isAIPanelOpen: boolean;
  toggleAIPanel: () => void;
  isDiagnosticsOpen: boolean;
  toggleDiagnosticsOpen: () => void;
  activeDiagnosticsTab: DiagnosticsTabId;
  setActiveDiagnosticsTab: (tab: DiagnosticsTabId) => void;
  isPipelineExpanded: boolean;
  togglePipelineExpanded: () => void;

  // Pipeline stage inspection
  selectedStage: PipelineStage | null;
  setSelectedStage: (stage: PipelineStage | null) => void;

  // Modals
  isSettingsOpen: boolean;
  setIsSettingsOpen: (open: boolean) => void;
  isNewProjectOpen: boolean;
  setIsNewProjectOpen: (open: boolean) => void;
  isHealthModalOpen: boolean;
  setIsHealthModalOpen: (open: boolean) => void;

  // Notifications
  notifications: ToastNotification[];
  addNotification: (type: 'info' | 'success' | 'warning' | 'error', title: string, message: string) => void;
  removeNotification: (id: string) => void;

  // Real compilation action trigger
  triggerCompilation: () => Promise<void>;
  triggerAnalysis: () => void;
  saveCode: () => void;
}

const defaultSettings: EditorSettings = {
  fontSize: 14,
  tabSize: 4,
  minimap: true,
  lineNumbers: true,
  wordWrap: false,
  theme: 'vs-dark',
};

const StudioContext = createContext<StudioContextType | undefined>(undefined);

export const StudioProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [activePage, setActivePage] = useState<PageId>('studio');
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState<boolean>(false);

  // Editor state
  const defaultSample = CODE_SAMPLES[0];
  const [code, setCodeState] = useState<string>(defaultSample.code);
  const [originalCode, setOriginalCode] = useState<string>(defaultSample.code);
  const [activeSampleId, setActiveSampleId] = useState<string>(defaultSample.id);
  const [activeFilename, setActiveFilename] = useState<string>('main.nl');
  const [editorSettings, setEditorSettings] = useState<EditorSettings>(defaultSettings);

  // Multi-file Project & Tabs state
  const [projects, setProjects] = useState<ProjectSummaryItem[]>([]);
  const [activeProjectId, setActiveProjectId] = useState<number | null>(null);
  const [activeProjectName, setActiveProjectName] = useState<string>('MyProject');
  const [projectFiles, setProjectFiles] = useState<Record<string, string>>({
    'main.nl': defaultSample.code,
    'modules/mathematics.nl': 'kaam jama(a, b):\n    wapas a + b\n',
  });
  const [savedFiles, setSavedFiles] = useState<Record<string, string>>({
    'main.nl': defaultSample.code,
    'modules/mathematics.nl': 'kaam jama(a, b):\n    wapas a + b\n',
  });
  const [openTabs, setOpenTabs] = useState<string[]>(['main.nl']);
  const [isExplorerOpen, setIsExplorerOpen] = useState<boolean>(true);

  // Real Compiler Execution state
  const [optimizationLevel, setOptimizationLevelState] = useState<OptimizationLevel>('O1');
  const [isExecuting, setIsExecuting] = useState<boolean>(false);
  const [executionResult, setExecutionResult] = useState<VMExecuteResponse | null>(null);
  const [unifiedDiagnostics, setUnifiedDiagnostics] = useState<UnifiedDiagnosticItem[]>([]);
  const [lastExecutionError, setLastExecutionError] = useState<string | null>(null);

  // Interactive Input Session state
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [waitingInputPrompt, setWaitingInputPrompt] = useState<string | null>(null);
  const [isSubmittingInput, setIsSubmittingInput] = useState<boolean>(false);

  // Lexer Tokens state
  const [tokens, setTokens] = useState<TokenItem[]>([]);
  const [tokenStats, setTokenStats] = useState<LexerSourceStats | null>(null);
  const [lexerErrors, setLexerErrors] = useState<LexicalDiagnostic[]>([]);
  const [isTokensLoading, setIsTokensLoading] = useState<boolean>(false);
  const [isTokensStale, setIsTokensStale] = useState<boolean>(false);

  // AST state
  const [astRoot, setAstRoot] = useState<ASTNodeDict | null>(null);
  const [parserStats, setParserStats] = useState<ParserStats | null>(null);
  const [syntaxErrors, setSyntaxErrors] = useState<SyntaxDiagnostic[]>([]);
  const [isASTLoading, setIsASTLoading] = useState<boolean>(false);
  const [isASTStale, setIsASTStale] = useState<boolean>(false);

  // Semantic & Symbol Table state
  const [symbolTable, setSymbolTable] = useState<SymbolTableData | null>(null);
  const [semanticErrors, setSemanticErrors] = useState<SemanticDiagnostic[]>([]);
  const [semanticStats, setSemanticStats] = useState<SemanticStats | null>(null);
  const [isSemanticLoading, setIsSemanticLoading] = useState<boolean>(false);
  const [isSemanticStale, setIsSemanticStale] = useState<boolean>(false);

  // IR state
  const [irInstructions, setIRInstructions] = useState<IRInstructionItem[]>([]);
  const [irStats, setIRStats] = useState<IRStats | null>(null);
  const [isIRLoading, setIsIRLoading] = useState<boolean>(false);
  const [isIRStale, setIsIRStale] = useState<boolean>(false);

  // Optimization state
  const [optimizationResult, setOptimizationResult] = useState<OptimizationResponse | null>(null);
  const [isOptimizationLoading, setIsOptimizationLoading] = useState<boolean>(false);
  const [isOptimizationStale, setIsOptimizationStale] = useState<boolean>(false);

  // Bytecode state
  const [bytecodeInstructions, setBytecodeInstructions] = useState<BytecodeInstructionItem[]>([]);
  const [bytecodeStats, setBytecodeStats] = useState<CodegenStats | null>(null);
  const [assemblyText, setAssemblyText] = useState<string>('');
  const [isBytecodeLoading, setIsBytecodeLoading] = useState<boolean>(false);
  const [isBytecodeStale, setIsBytecodeStale] = useState<boolean>(false);

  // VM Interactive Debugger State
  const [debugSession, setDebugSession] = useState<VMDebugResponse | null>(null);
  const [debugSnapshots, setDebugSnapshots] = useState<VMDebugSnapshot[]>([]);
  const [currentDebugStep, setCurrentDebugStep] = useState<number>(0);
  const [isDebuggerActive, setIsDebuggerActive] = useState<boolean>(false);
  const [isDebuggerPlaying, setIsDebuggerPlaying] = useState<boolean>(false);
  const [isDebuggerLoading, setIsDebuggerLoading] = useState<boolean>(false);
  const [debuggerError, setDebuggerError] = useState<string | null>(null);
  const [instructionBreakpoints, setInstructionBreakpoints] = useState<Set<number>>(new Set());
  const [lineBreakpoints, setLineBreakpoints] = useState<Set<number>>(new Set());

  // AI Diagnostic Analysis state
  const [selectedAIDiagnostic, setSelectedAIDiagnostic] = useState<UnifiedDiagnosticItem | null>(null);
  const [aiAnalysisResult, setAiAnalysisResult] = useState<AIAnalyzeResponse | null>(null);
  const [isAILoading, setIsAILoading] = useState<boolean>(false);
  const [aiError, setAiError] = useState<string | null>(null);
  const [isAIStale, setIsAIStale] = useState<boolean>(false);
  const [aiAnalysisSourceCode, setAiAnalysisSourceCode] = useState<string>('');

  // Panel toggles
  const [isAIPanelOpen, setIsAIPanelOpen] = useState<boolean>(true);
  const [isDiagnosticsOpen, setIsDiagnosticsOpen] = useState<boolean>(true);
  const [activeDiagnosticsTab, setActiveDiagnosticsTab] = useState<DiagnosticsTabId>('diagnostics');
  const [isPipelineExpanded, setIsPipelineExpanded] = useState<boolean>(true);
  const [selectedStage, setSelectedStage] = useState<PipelineStage | null>(null);

  // Modals
  const [isSettingsOpen, setIsSettingsOpen] = useState<boolean>(false);
  const [isNewProjectOpen, setIsNewProjectOpen] = useState<boolean>(false);
  const [isHealthModalOpen, setIsHealthModalOpen] = useState<boolean>(false);

  // Notifications
  const [notifications, setNotifications] = useState<ToastNotification[]>([]);

  const addNotification = useCallback(
    (type: 'info' | 'success' | 'warning' | 'error', title: string, message: string) => {
      const id = `${Date.now()}-${Math.random().toString(36).substring(2, 7)}`;
      const newNotif: ToastNotification = { id, type, title, message, timestamp: Date.now() };
      setNotifications((prev) => [newNotif, ...prev.slice(0, 4)]);

      // Auto dismiss after 4 seconds
      setTimeout(() => {
        setNotifications((prev) => prev.filter((n) => n.id !== id));
      }, 4000);
    },
    []
  );

  const removeNotification = useCallback((id: string) => {
    setNotifications((prev) => prev.filter((n) => n.id !== id));
  }, []);

  const toggleSidebar = useCallback(() => {
    setIsSidebarCollapsed((prev) => !prev);
  }, []);

  const toggleAIPanel = useCallback(() => {
    setIsAIPanelOpen((prev) => !prev);
  }, []);

  const toggleDiagnosticsOpen = useCallback(() => {
    setIsDiagnosticsOpen((prev) => !prev);
  }, []);

  const togglePipelineExpanded = useCallback(() => {
    setIsPipelineExpanded((prev) => !prev);
  }, []);

  const refreshSemantics = useCallback(async (targetCode?: string) => {
    const codeToAnalyze = targetCode !== undefined ? targetCode : code;
    if (!codeToAnalyze.trim()) {
      setSymbolTable(null);
      setSemanticErrors([]);
      setSemanticStats(null);
      setIsSemanticStale(false);
      return;
    }

    setIsSemanticLoading(true);
    try {
      const semRes = await compilerService.analyzeSemantics(codeToAnalyze, projectFiles, activeFilename);
      setSymbolTable(semRes.symbol_table || null);
      setSemanticErrors(semRes.semantic_errors || []);
      setSemanticStats(semRes.stats || null);
      setIsSemanticStale(false);
    } catch (err) {
      console.error('Error analyzing semantics:', err);
    } finally {
      setIsSemanticLoading(false);
    }
  }, [code, projectFiles, activeFilename]);

  const refreshTokensAndAST = useCallback(async (targetCode?: string) => {
    const codeToAnalyze = targetCode !== undefined ? targetCode : code;
    if (!codeToAnalyze.trim()) {
      setTokens([]);
      setAstRoot(null);
      setSymbolTable(null);
      setSemanticErrors([]);
      return;
    }

    setIsTokensLoading(true);
    setIsASTLoading(true);
    setIsSemanticLoading(true);

    try {
      const [lexRes, parseRes, semRes] = await Promise.allSettled([
        compilerService.analyzeLexer(codeToAnalyze),
        compilerService.parseAST(codeToAnalyze),
        compilerService.analyzeSemantics(codeToAnalyze, projectFiles, activeFilename),
      ]);

      if (lexRes.status === 'fulfilled') {
        setTokens(lexRes.value.tokens || []);
        setTokenStats(lexRes.value.source_stats || null);
        setLexerErrors(lexRes.value.errors || []);
        setIsTokensStale(false);
      }

      if (parseRes.status === 'fulfilled') {
        setAstRoot(parseRes.value.ast || null);
        setParserStats(parseRes.value.statistics || null);
        setSyntaxErrors(parseRes.value.errors || []);
        setIsASTStale(false);
      }

      if (semRes.status === 'fulfilled') {
        setSymbolTable(semRes.value.symbol_table || null);
        setSemanticErrors(semRes.value.semantic_errors || []);
        setSemanticStats(semRes.value.stats || null);
        setIsSemanticStale(false);
      }
    } catch (err) {
      console.error('Error analyzing tokens and AST:', err);
    } finally {
      setIsTokensLoading(false);
      setIsASTLoading(false);
      setIsSemanticLoading(false);
    }
  }, [code, projectFiles, activeFilename]);

  const refreshIRAndBytecode = useCallback(async (targetCode?: string) => {
    const codeToAnalyze = targetCode !== undefined ? targetCode : code;
    if (!codeToAnalyze.trim()) {
      setIRInstructions([]);
      setIRStats(null);
      setOptimizationResult(null);
      setBytecodeInstructions([]);
      setBytecodeStats(null);
      setAssemblyText('');
      setIsIRStale(false);
      setIsOptimizationStale(false);
      setIsBytecodeStale(false);
      return;
    }

    setIsIRLoading(true);
    setIsOptimizationLoading(true);
    setIsBytecodeLoading(true);

    const [irRes, optRes, bcRes] = await Promise.allSettled([
      compilerService.generateIR(codeToAnalyze),
      compilerService.optimizeIR(codeToAnalyze, optimizationLevel),
      compilerService.generateBytecode(codeToAnalyze, optimizationLevel),
    ]);

    if (irRes.status === 'fulfilled') {
      setIRInstructions(irRes.value.instructions || []);
      setIRStats(irRes.value.stats || null);
      setIsIRStale(false);
    }

    if (optRes.status === 'fulfilled') {
      setOptimizationResult(optRes.value);
      setIsOptimizationStale(false);
    }

    if (bcRes.status === 'fulfilled') {
      setBytecodeInstructions(bcRes.value.bytecode_instructions || []);
      setBytecodeStats(bcRes.value.stats || null);
      setAssemblyText(bcRes.value.assembly_text || '');
      setIsBytecodeStale(false);
    }

    setIsIRLoading(false);
    setIsOptimizationLoading(false);
    setIsBytecodeLoading(false);
  }, [code, optimizationLevel]);

  // Initial load tokens, AST, IR, and CFG on mount
  useEffect(() => {
    refreshTokensAndAST(defaultSample.code);
    refreshIRAndBytecode(defaultSample.code);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const setOptimizationLevel = useCallback((level: OptimizationLevel) => {
    setOptimizationLevelState(level);
    setIsOptimizationStale(true);
    setIsBytecodeStale(true);
  }, []);

  const setCode = useCallback((newCode: string) => {
    setCodeState(newCode);
    setIsTokensStale(true);
    setIsASTStale(true);
    setIsSemanticStale(true);
    setIsIRStale(true);
    setIsOptimizationStale(true);
    setIsBytecodeStale(true);
    setIsAIStale(true);
  }, []);

  const loadSample = useCallback(
    (sampleId: string) => {
      const sample = CODE_SAMPLES.find((s) => s.id === sampleId) || CODE_SAMPLES[0];
      setCodeState(sample.code);
      setOriginalCode(sample.code);
      setActiveSampleId(sample.id);
      setActiveFilename(sample.filename);
      refreshTokensAndAST(sample.code);
      refreshIRAndBytecode(sample.code);
      setSelectedAIDiagnostic(null);
      setAiAnalysisResult(null);
      setAiError(null);
      setIsAIStale(false);
      setAiAnalysisSourceCode('');
      addNotification(
        'info',
        'Sample Loaded',
        `Loaded "${sample.title}" into editor buffer.`
      );
    },
    [addNotification, refreshTokensAndAST, refreshIRAndBytecode]
  );

  const resetCode = useCallback(() => {
    const currentSample = CODE_SAMPLES.find((s) => s.id === activeSampleId) || defaultSample;
    setCodeState(currentSample.code);
    refreshTokensAndAST(currentSample.code);
    refreshIRAndBytecode(currentSample.code);
    addNotification('info', 'Code Reset', `Editor content reset to default ${currentSample.title}.`);
  }, [activeSampleId, defaultSample, addNotification, refreshTokensAndAST, refreshIRAndBytecode]);

  const saveCode = useCallback(() => {
    setOriginalCode(code);
    addNotification('success', 'File Saved', `Buffer ${activeFilename} saved locally.`);
  }, [code, activeFilename, addNotification]);

  const clearOutput = useCallback(() => {
    setExecutionResult(null);
    setUnifiedDiagnostics([]);
    setLastExecutionError(null);
    setActiveSessionId(null);
    setWaitingInputPrompt(null);
    setSelectedAIDiagnostic(null);
    setAiAnalysisResult(null);
    setAiError(null);
    setIsAIStale(false);
    setAiAnalysisSourceCode('');
    addNotification('info', 'Console Cleared', 'Output and diagnostics buffer reset.');
  }, [addNotification]);

  const isDirty = useMemo(() => code !== originalCode, [code, originalCode]);

  const updateEditorSettings = useCallback((newSettings: Partial<EditorSettings>) => {
    setEditorSettings((prev) => ({ ...prev, ...newSettings }));
  }, []);

  const handleExecutionFinalResponse = useCallback(
    (response: VMExecuteResponse) => {
      setExecutionResult(response);
      const diags = compilerService.extractUnifiedDiagnostics(response);
      setUnifiedDiagnostics(diags);

      if (response.execution_status === 'waiting_for_input') {
        setActiveSessionId(response.session_id || null);
        setWaitingInputPrompt(response.input_prompt ?? '');
        setActiveDiagnosticsTab('output');
        return;
      }

      setActiveSessionId(null);
      setWaitingInputPrompt(null);

      if (response.success) {
        addNotification(
          'success',
          'Execution Succeeded',
          `Program completed in ${response.stats.execution_time_ms}ms (${response.stats.step_count} steps).`
        );
        setActiveDiagnosticsTab('output');
      } else if (response.execution_status === 'cancelled') {
        addNotification('warning', 'Execution Cancelled', 'Program execution was cancelled by user.');
        setActiveDiagnosticsTab('output');
      } else if (!response.compilation_success) {
        addNotification(
          'error',
          'Compilation Failed',
          `Compilation halted with ${diags.length} diagnostic error(s).`
        );
        setActiveDiagnosticsTab('diagnostics');
      } else {
        addNotification(
          'error',
          'Runtime Error',
          `Virtual machine encountered a runtime fault: ${response.diagnostics.runtime_diagnostics[0]?.message || 'Execution error'}`
        );
        setActiveDiagnosticsTab('diagnostics');
      }

      compilerService.recordCompilation({
        source_code: code,
        optimization_level: optimizationLevel,
        compilation_success: response.compilation_success,
        execution_status: response.execution_status,
        execution_time_ms: response.stats.execution_time_ms,
        step_count: response.stats.step_count,
        program_output: response.program_output,
        output_text: response.output_text,
        diagnostic_count: diags.length,
        diagnostics: diags,
      }).catch(() => {});
    },
    [addNotification, code, optimizationLevel]
  );

  // Real compiler and execution pipeline trigger
  const triggerCompilation = useCallback(async () => {
    if (!code.trim()) {
      addNotification('warning', 'Empty Source', 'Please write or select NeuroLang code before running compilation.');
      return;
    }

    setIsExecuting(true);
    setIsTokensLoading(true);
    setIsASTLoading(true);
    setIsSemanticLoading(true);
    setIsIRLoading(true);
    setIsOptimizationLoading(true);
    setIsBytecodeLoading(true);
    setLastExecutionError(null);
    setActiveSessionId(null);
    setWaitingInputPrompt(null);
    setIsDiagnosticsOpen(true);

    try {
      const [execRes, lexRes, parseRes, semRes, irRes, optRes, bcRes] = await Promise.allSettled([
        compilerService.execute({
          source_code: code,
          optimization_level: optimizationLevel,
          max_steps: 100000,
          trace_enabled: false,
          project_files: projectFiles,
          current_file: activeFilename,
          interactive: true,
        }),
        compilerService.analyzeLexer(code),
        compilerService.parseAST(code),
        compilerService.analyzeSemantics(code, projectFiles, activeFilename),
        compilerService.generateIR(code),
        compilerService.optimizeIR(code, optimizationLevel),
        compilerService.generateBytecode(code, optimizationLevel),
      ]);

      // 1. Process Lexer Tokens
      if (lexRes.status === 'fulfilled') {
        setTokens(lexRes.value.tokens || []);
        setTokenStats(lexRes.value.source_stats || null);
        setLexerErrors(lexRes.value.errors || []);
        setIsTokensStale(false);
      }

      // 2. Process Parser AST
      if (parseRes.status === 'fulfilled') {
        setAstRoot(parseRes.value.ast || null);
        setParserStats(parseRes.value.statistics || null);
        setSyntaxErrors(parseRes.value.errors || []);
        setIsASTStale(false);
      }

      // 3. Process Semantic & Symbol Table
      if (semRes.status === 'fulfilled') {
        setSymbolTable(semRes.value.symbol_table || null);
        setSemanticErrors(semRes.value.semantic_errors || []);
        setSemanticStats(semRes.value.stats || null);
        setIsSemanticStale(false);
      }

      // 4. Process IR
      if (irRes.status === 'fulfilled') {
        setIRInstructions(irRes.value.instructions || []);
        setIRStats(irRes.value.stats || null);
        setIsIRStale(false);
      }

      // 5. Process Optimization
      if (optRes.status === 'fulfilled') {
        setOptimizationResult(optRes.value);
        setIsOptimizationStale(false);
      }

      // 6. Process Bytecode
      if (bcRes.status === 'fulfilled') {
        setBytecodeInstructions(bcRes.value.bytecode_instructions || []);
        setBytecodeStats(bcRes.value.stats || null);
        setAssemblyText(bcRes.value.assembly_text || '');
        setIsBytecodeStale(false);
      }

      // 7. Process Execution Result (may pause with waiting_for_input)
      if (execRes.status === 'fulfilled') {
        handleExecutionFinalResponse(execRes.value);
      } else {
        const errorMsg = execRes.reason instanceof Error ? execRes.reason.message : 'Unknown communication error';
        setLastExecutionError(errorMsg);
        const networkDiag: UnifiedDiagnosticItem = {
          stage: 'network',
          code: 'NET001',
          message: errorMsg,
          severity: 'error',
        };
        setUnifiedDiagnostics([networkDiag]);
        addNotification('error', 'Execution Error', errorMsg);
        setActiveDiagnosticsTab('diagnostics');
      }
    } finally {
      setIsExecuting(false);
      setIsTokensLoading(false);
      setIsASTLoading(false);
      setIsSemanticLoading(false);
      setIsIRLoading(false);
      setIsOptimizationLoading(false);
      setIsBytecodeLoading(false);
    }
  }, [code, optimizationLevel, projectFiles, activeFilename, addNotification, handleExecutionFinalResponse]);

  const submitProgramInput = useCallback(async (value: string) => {
    if (!activeSessionId) return;
    setIsSubmittingInput(true);
    try {
      const response = await compilerService.submitInput(activeSessionId, value);
      handleExecutionFinalResponse(response);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to submit input';
      setLastExecutionError(msg);
      setActiveSessionId(null);
      setWaitingInputPrompt(null);
      addNotification('error', 'Input Error', msg);
    } finally {
      setIsSubmittingInput(false);
    }
  }, [activeSessionId, handleExecutionFinalResponse, addNotification]);

  const cancelProgramExecution = useCallback(async () => {
    if (!activeSessionId) return;
    setIsSubmittingInput(true);
    try {
      const response = await compilerService.cancelExecution(activeSessionId);
      handleExecutionFinalResponse(response);
    } catch {
      setActiveSessionId(null);
      setWaitingInputPrompt(null);
    } finally {
      setIsSubmittingInput(false);
    }
  }, [activeSessionId, handleExecutionFinalResponse]);

  // Explain diagnostic with AI (Gemini)
  const explainDiagnostic = useCallback(async (diagnostic: UnifiedDiagnosticItem) => {
    setSelectedAIDiagnostic(diagnostic);
    setIsAILoading(true);
    setAiError(null);
    setIsAIStale(false);
    setIsAIPanelOpen(true);

    try {
      const currentCode = code;
      const res = await compilerService.analyzeWithAI({
        source_code: currentCode,
        diagnostic_references: [diagnostic.code],
        include_suggested_fix: true,
        allow_offline_fallback: true,
      });

      setAiAnalysisResult(res);
      setAiAnalysisSourceCode(currentCode);
      setIsAIStale(false);
      const providerLabel = res.is_fallback ? 'Compiler Fallback' : 'Gemini AI';
      addNotification('success', 'Explanation Ready', `${providerLabel} analyzed diagnostic ${diagnostic.code}.`);

      // Record AI debug session into persistent database
      compilerService.recordAISession({
        source_code: currentCode,
        diagnostic_code: diagnostic.code,
        diagnostic_stage: diagnostic.stage,
        diagnostic_message: diagnostic.message,
        diagnostic_line: diagnostic.line,
        diagnostic_column: diagnostic.column,
        explanation: res.explanation,
        root_cause: res.why,
        suggested_fix: res.suggested_fix,
        suggested_code: res.suggested_code,
        confidence: res.confidence,
      }).catch(() => {
        // Non-blocking
      });
    } catch (err: unknown) {
      const errMsg = err instanceof Error ? err.message : 'Failed to obtain AI analysis.';
      setAiError(errMsg);
      setAiAnalysisResult(null);
      addNotification('error', 'AI Analysis Failed', errMsg);
    } finally {
      setIsAILoading(false);
    }
  }, [code, addNotification]);

  // Apply suggested fix from AI
  const applySuggestedFix = useCallback(() => {
    if (!aiAnalysisResult?.suggested_code) {
      addNotification('warning', 'No Code Suggested', 'The AI analysis does not include a replacement code suggestion.');
      return;
    }

    if (code !== aiAnalysisSourceCode) {
      addNotification(
        'error',
        'Stale Suggestion Rejected',
        'The source code has been edited since this AI suggestion was generated. Please re-run compilation and request an updated explanation.'
      );
      return;
    }

    // Apply the fix to the editor
    setCodeState(aiAnalysisResult.suggested_code);
    setIsTokensStale(true);
    setIsASTStale(true);
    setIsIRStale(true);
    setIsOptimizationStale(true);
    setIsBytecodeStale(true);
    setIsAIStale(true);

    addNotification(
      'success',
      'Suggested Fix Applied',
      'Code editor updated with AI proposed correction. Re-run compilation to verify the fix.'
    );
  }, [aiAnalysisResult, code, aiAnalysisSourceCode, addNotification]);

  const clearAIAnalysis = useCallback(() => {
    setSelectedAIDiagnostic(null);
    setAiAnalysisResult(null);
    setAiError(null);
    setIsAIStale(false);
    setAiAnalysisSourceCode('');
  }, []);

  // Debugger Actions
  const toggleInstructionBreakpoint = useCallback((ip: number) => {
    setInstructionBreakpoints((prev) => {
      const next = new Set(prev);
      if (next.has(ip)) {
        next.delete(ip);
      } else {
        next.add(ip);
      }
      return next;
    });
  }, []);

  const toggleLineBreakpoint = useCallback((line: number) => {
    setLineBreakpoints((prev) => {
      const next = new Set(prev);
      if (next.has(line)) {
        next.delete(line);
      } else {
        next.add(line);
      }
      return next;
    });
  }, []);

  const startDebugger = useCallback(async () => {
    setIsDebuggerLoading(true);
    setDebuggerError(null);
    setIsDebuggerPlaying(false);
    try {
      const res = await compilerService.debugProgram({
        source_code: code,
        optimization_level: optimizationLevel,
        max_steps: 3000,
        breakpoints: Array.from(instructionBreakpoints),
        line_breakpoints: Array.from(lineBreakpoints),
      });

      if (!res.compilation_success) {
        setDebuggerError('Compilation failed. Please fix syntax or semantic errors before debugging.');
        addNotification('error', 'Debugger Failed', 'Compilation errors must be resolved to start debug session.');
        return;
      }

      setDebugSession(res);
      setDebugSnapshots(res.snapshots || []);
      setCurrentDebugStep(0);
      setIsDebuggerActive(true);
      addNotification('info', 'Debugger Started', `Loaded ${res.snapshots.length} execution step snapshots.`);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Debugger failed to start';
      setDebuggerError(msg);
      addNotification('error', 'Debugger Error', msg);
    } finally {
      setIsDebuggerLoading(false);
    }
  }, [code, optimizationLevel, instructionBreakpoints, lineBreakpoints, addNotification]);

  const stopDebugger = useCallback(() => {
    setIsDebuggerActive(false);
    setIsDebuggerPlaying(false);
    setCurrentDebugStep(0);
    setDebugSnapshots([]);
    setDebugSession(null);
  }, []);

  const stepForward = useCallback(() => {
    setCurrentDebugStep((prev) => {
      if (prev < debugSnapshots.length - 1) {
        return prev + 1;
      }
      return prev;
    });
  }, [debugSnapshots.length]);

  const stepBackward = useCallback(() => {
    setCurrentDebugStep((prev) => {
      if (prev > 0) {
        return prev - 1;
      }
      return 0;
    });
  }, []);

  const jumpToStep = useCallback((stepIndex: number) => {
    if (stepIndex >= 0 && stepIndex < debugSnapshots.length) {
      setCurrentDebugStep(stepIndex);
    }
  }, [debugSnapshots.length]);

  const playDebugger = useCallback(() => {
    if (currentDebugStep < debugSnapshots.length - 1) {
      setIsDebuggerPlaying(true);
    }
  }, [currentDebugStep, debugSnapshots.length]);

  const pauseDebugger = useCallback(() => {
    setIsDebuggerPlaying(false);
  }, []);

  const restartDebugger = useCallback(() => {
    setIsDebuggerPlaying(false);
    setCurrentDebugStep(0);
  }, []);

  // Timer loop for playDebugger
  useEffect(() => {
    let timer: any = null;
    if (isDebuggerPlaying && isDebuggerActive) {
      timer = setInterval(() => {
        setCurrentDebugStep((prev) => {
          if (prev >= debugSnapshots.length - 1) {
            setIsDebuggerPlaying(false);
            return prev;
          }
          return prev + 1;
        });
      }, 400);
    }
    return () => {
      if (timer) clearInterval(timer);
    };
  }, [isDebuggerPlaying, isDebuggerActive, debugSnapshots.length]);

  // AI analysis trigger (direct action from header or AI panel)
  const triggerAnalysis = useCallback(() => {
    if (unifiedDiagnostics.length > 0) {
      const firstError = unifiedDiagnostics.find((d) => d.severity === 'error') || unifiedDiagnostics[0];
      explainDiagnostic(firstError);
    } else {
      addNotification(
        'info',
        'No Errors Detected',
        'Run compilation first. If any compiler errors occur, you can explain them with AI.'
      );
    }
  }, [unifiedDiagnostics, explainDiagnostic, addNotification]);

  // Sync active editor changes into projectFiles map
  useEffect(() => {
    setProjectFiles((prev) => {
      if (prev[activeFilename] === code) return prev;
      return { ...prev, [activeFilename]: code };
    });
  }, [code, activeFilename]);

  // Load initial multi-file project from backend on mount
  const selectProject = useCallback(async (projectId: number) => {
    try {
      const detail = await compilerService.getProject(projectId);
      const fileMap: Record<string, string> = {};
      for (const f of detail.files) {
        fileMap[f.path] = f.content;
      }
      const entry = fileMap['main.nl'] !== undefined ? 'main.nl' : Object.keys(fileMap)[0] || 'main.nl';
      setActiveProjectId(detail.id);
      setActiveProjectName(detail.name);
      setProjectFiles(fileMap);
      setSavedFiles(fileMap);
      setOpenTabs([entry]);
      setActiveFilename(entry);
      setCodeState(fileMap[entry] ?? '');
      setOriginalCode(fileMap[entry] ?? '');
    } catch {
      // Offline / backend not started yet: keep local default project
    }
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const list = await compilerService.listProjects();
        setProjects(list);
        if (list.length > 0) {
          await selectProject(list[0].id);
        }
      } catch {
        // Ignore if backend is offline during initial render
      }
    })();
  }, [selectProject]);

  const dirtyFiles = useMemo(() => {
    const map: Record<string, boolean> = {};
    for (const path of Object.keys(projectFiles)) {
      if (projectFiles[path] !== (savedFiles[path] ?? '')) {
        map[path] = true;
      }
    }
    return map;
  }, [projectFiles, savedFiles]);

  const toggleExplorer = useCallback(() => setIsExplorerOpen((prev) => !prev), []);

  const openFile = useCallback((path: string) => {
    setOpenTabs((prev) => (prev.includes(path) ? prev : [...prev, path]));
    setActiveFilename(path);
    const content = projectFiles[path] ?? '';
    setCodeState(content);
    setOriginalCode(savedFiles[path] ?? content);
  }, [projectFiles, savedFiles]);

  const closeTab = useCallback((path: string) => {
    setOpenTabs((prev) => {
      const next = prev.filter((t) => t !== path);
      if (path === activeFilename && next.length > 0) {
        const nextActive = next[next.length - 1];
        setActiveFilename(nextActive);
        setCodeState(projectFiles[nextActive] ?? '');
        setOriginalCode(savedFiles[nextActive] ?? '');
      }
      return next;
    });
  }, [activeFilename, projectFiles, savedFiles]);

  const closeOtherTabs = useCallback((path: string) => {
    setOpenTabs([path]);
    setActiveFilename(path);
    setCodeState(projectFiles[path] ?? '');
    setOriginalCode(savedFiles[path] ?? '');
  }, [projectFiles, savedFiles]);

  const closeAllTabs = useCallback(() => {
    setOpenTabs([]);
  }, []);

  const createNewFile = useCallback(async (path: string, initialContent: string = '# New NeuroLang File\n') => {
    const clean = path.trim().replace(/^\/+/, '');
    if (!clean) return;
    setProjectFiles((prev) => ({ ...prev, [clean]: initialContent }));
    setSavedFiles((prev) => ({ ...prev, [clean]: initialContent }));
    setOpenTabs((prev) => (prev.includes(clean) ? prev : [...prev, clean]));
    setActiveFilename(clean);
    setCodeState(initialContent);
    setOriginalCode(initialContent);
    if (activeProjectId !== null) {
      try {
        await compilerService.saveProjectFile(activeProjectId, clean, initialContent);
      } catch { /* ignore */ }
    }
    addNotification('success', 'File Created', `Created ${clean}`);
  }, [activeProjectId, addNotification]);

  const renameFile = useCallback(async (oldPath: string, newPath: string) => {
    const cleanNew = newPath.trim().replace(/^\/+/, '');
    if (!cleanNew || cleanNew === oldPath) return;
    const content = projectFiles[oldPath] ?? '';
    setProjectFiles((prev) => {
      const copy = { ...prev };
      delete copy[oldPath];
      copy[cleanNew] = content;
      return copy;
    });
    setSavedFiles((prev) => {
      const copy = { ...prev };
      delete copy[oldPath];
      copy[cleanNew] = content;
      return copy;
    });
    setOpenTabs((prev) => prev.map((t) => (t === oldPath ? cleanNew : t)));
    if (activeFilename === oldPath) setActiveFilename(cleanNew);
    if (activeProjectId !== null) {
      try {
        await compilerService.renameProjectFile(activeProjectId, oldPath, cleanNew);
      } catch { /* ignore */ }
    }
  }, [activeProjectId, activeFilename, projectFiles]);

  const deleteFile = useCallback(async (path: string) => {
    setProjectFiles((prev) => {
      const copy = { ...prev };
      delete copy[path];
      return copy;
    });
    closeTab(path);
    if (activeProjectId !== null) {
      try {
        await compilerService.deleteProjectFile(activeProjectId, path);
      } catch { /* ignore */ }
    }
    addNotification('info', 'File Deleted', `Removed ${path}`);
  }, [activeProjectId, closeTab, addNotification]);

  const saveAllFiles = useCallback(async () => {
    if (activeProjectId !== null) {
      try {
        await Promise.all(
          Object.entries(projectFiles).map(([p, c]) =>
            compilerService.saveProjectFile(activeProjectId, p, c)
          )
        );
      } catch { /* ignore */ }
    }
    setSavedFiles({ ...projectFiles });
    setOriginalCode(code);
    addNotification('success', 'All Files Saved', `Saved ${Object.keys(projectFiles).length} file(s).`);
  }, [activeProjectId, projectFiles, code, addNotification]);

  const createNewProject = useCallback(async (name: string, description: string = '') => {
    try {
      const created = await compilerService.createProject(name, description);
      const list = await compilerService.listProjects();
      setProjects(list);
      await selectProject(created.id);
      addNotification('success', 'Project Created', `Opened project "${name}".`);
    } catch (err: unknown) {
      addNotification('error', 'Project Error', err instanceof Error ? err.message : 'Failed to create project');
    }
  }, [selectProject, addNotification]);

  const value = useMemo(
    () => ({
      activePage,
      setActivePage,
      isSidebarCollapsed,
      toggleSidebar,
      code,
      setCode,
      activeSampleId,
      loadSample,
      resetCode,
      isDirty,
      activeFilename,
      setActiveFilename,
      projects,
      activeProjectId,
      activeProjectName,
      projectFiles,
      openTabs,
      dirtyFiles,
      openFile,
      closeTab,
      closeOtherTabs,
      closeAllTabs,
      createNewFile,
      renameFile,
      deleteFile,
      saveAllFiles,
      selectProject,
      createNewProject,
      isExplorerOpen,
      toggleExplorer,
      editorSettings,
      updateEditorSettings,
      optimizationLevel,
      setOptimizationLevel,
      isExecuting,
      executionResult,
      unifiedDiagnostics,
      lastExecutionError,
      clearOutput,
      // Interactive Input
      activeSessionId,
      waitingInputPrompt,
      isSubmittingInput,
      submitProgramInput,
      cancelProgramExecution,
      // Lexer Tokens
      tokens,
      tokenStats,
      lexerErrors,
      isTokensLoading,
      isTokensStale,
      // AST
      astRoot,
      parserStats,
      syntaxErrors,
      isASTLoading,
      isASTStale,
      refreshTokensAndAST,
      // Semantic & Symbol Table
      symbolTable,
      semanticErrors,
      semanticStats,
      isSemanticLoading,
      isSemanticStale,
      refreshSemantics,
      // IR
      irInstructions,
      irStats,
      isIRLoading,
      isIRStale,
      // Optimization
      optimizationResult,
      isOptimizationLoading,
      isOptimizationStale,
      // Bytecode
      bytecodeInstructions,
      bytecodeStats,
      assemblyText,
      isBytecodeLoading,
      isBytecodeStale,
      refreshIRAndBytecode,
      // VM Debugger
      debugSession,
      debugSnapshots,
      currentDebugStep,
      isDebuggerActive,
      isDebuggerPlaying,
      isDebuggerLoading,
      debuggerError,
      instructionBreakpoints,
      lineBreakpoints,
      toggleInstructionBreakpoint,
      toggleLineBreakpoint,
      startDebugger,
      stopDebugger,
      stepForward,
      stepBackward,
      jumpToStep,
      playDebugger,
      pauseDebugger,
      restartDebugger,
      // AI Diagnostic Analysis & Fix Application
      selectedAIDiagnostic,
      setSelectedAIDiagnostic,
      aiAnalysisResult,
      isAILoading,
      aiError,
      isAIStale,
      explainDiagnostic,
      applySuggestedFix,
      clearAIAnalysis,
      isAIPanelOpen,
      toggleAIPanel,
      isDiagnosticsOpen,
      toggleDiagnosticsOpen,
      activeDiagnosticsTab,
      setActiveDiagnosticsTab,
      isPipelineExpanded,
      togglePipelineExpanded,
      selectedStage,
      setSelectedStage,
      isSettingsOpen,
      setIsSettingsOpen,
      isNewProjectOpen,
      setIsNewProjectOpen,
      isHealthModalOpen,
      setIsHealthModalOpen,
      notifications,
      addNotification,
      removeNotification,
      triggerCompilation,
      triggerAnalysis,
      saveCode,
    }),
    [
      activePage,
      isSidebarCollapsed,
      toggleSidebar,
      code,
      setCode,
      activeSampleId,
      loadSample,
      resetCode,
      isDirty,
      activeFilename,
      projects,
      activeProjectId,
      activeProjectName,
      projectFiles,
      openTabs,
      dirtyFiles,
      openFile,
      closeTab,
      closeOtherTabs,
      closeAllTabs,
      createNewFile,
      renameFile,
      deleteFile,
      saveAllFiles,
      selectProject,
      createNewProject,
      isExplorerOpen,
      toggleExplorer,
      editorSettings,
      updateEditorSettings,
      optimizationLevel,
      isExecuting,
      executionResult,
      unifiedDiagnostics,
      lastExecutionError,
      clearOutput,
      activeSessionId,
      waitingInputPrompt,
      isSubmittingInput,
      submitProgramInput,
      cancelProgramExecution,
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
      // VM Debugger
      debugSession,
      debugSnapshots,
      currentDebugStep,
      isDebuggerActive,
      isDebuggerPlaying,
      isDebuggerLoading,
      debuggerError,
      instructionBreakpoints,
      lineBreakpoints,
      toggleInstructionBreakpoint,
      toggleLineBreakpoint,
      startDebugger,
      stopDebugger,
      stepForward,
      stepBackward,
      jumpToStep,
      playDebugger,
      pauseDebugger,
      restartDebugger,
      // AI Diagnostic Analysis & Fix Application
      selectedAIDiagnostic,
      setSelectedAIDiagnostic,
      aiAnalysisResult,
      isAILoading,
      aiError,
      isAIStale,
      explainDiagnostic,
      applySuggestedFix,
      clearAIAnalysis,
      isAIPanelOpen,
      toggleAIPanel,
      isDiagnosticsOpen,
      toggleDiagnosticsOpen,
      activeDiagnosticsTab,
      setActiveDiagnosticsTab,
      isPipelineExpanded,
      togglePipelineExpanded,
      selectedStage,
      isSettingsOpen,
      isNewProjectOpen,
      isHealthModalOpen,
      notifications,
      addNotification,
      removeNotification,
      triggerCompilation,
      triggerAnalysis,
      saveCode,
    ]
  );

  return <StudioContext.Provider value={value}>{children}</StudioContext.Provider>;
};

export const useStudio = (): StudioContextType => {
  const context = useContext(StudioContext);
  if (!context) {
    throw new Error('useStudio must be used within a StudioProvider');
  }
  return context;
};
