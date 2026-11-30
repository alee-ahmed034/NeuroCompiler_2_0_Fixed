export type PageId = 'dashboard' | 'studio' | 'visualizer' | 'errors' | 'docs' | 'learning' | 'health';

export type PipelineStageId =
  | 'source'
  | 'lexer'
  | 'parser'
  | 'semantic'
  | 'ir'
  | 'optimization'
  | 'codegen';

export interface PipelineStage {
  id: PipelineStageId;
  name: string;
  shortName: string;
  stepNumber: number;
  description: string;
  role: string;
  input: string;
  output: string;
  status: 'awaiting_integration' | 'scaffolded' | 'ready';
  statusLabel: string;
  implementedInChunk: string;
  technicalDetails: string[];
}

export interface EditorSettings {
  fontSize: number;
  tabSize: number;
  minimap: boolean;
  lineNumbers: boolean;
  wordWrap: boolean;
  theme: string;
}

export interface CodeSample {
  id: string;
  title: string;
  filename: string;
  description: string;
  category:
    | 'Starter'
    | 'Data Types'
    | 'Control Flow'
    | 'Functions'
    | 'Lists & Strings'
    | 'Modules'
    | 'Syntax Error Demo';
  code: string;
}

export interface ToastNotification {
  id: string;
  type: 'info' | 'success' | 'warning' | 'error';
  title: string;
  message: string;
  timestamp: number;
}

export type DiagnosticsTabId = 'diagnostics' | 'output' | 'tokens' | 'symbols';
