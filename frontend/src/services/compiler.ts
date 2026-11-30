/**
 * Compiler and NeuroVM Execution API Client Service
 */

import { apiClient } from './api';
import type {
  VMExecuteRequest,
  VMExecuteResponse,
  UnifiedDiagnosticItem,
  LexerAnalyzeResponse,
  ASTNodeDict,
  ParserParseResponse,
  IRGenerateResponse,
  OptimizationResponse,
  CodegenResponse,
  OptimizationLevel,
  SemanticAnalyzeResponse,
  AIAnalyzeRequest,
  AIAnalyzeResponse,
  VMDebugRequest,
  VMDebugResponse,
  ProjectSummaryItem,
  ProjectDetailItem,
  ProjectFileItem,
  DashboardStats,
  CompilationSessionItem,
  AIDebugSessionItem,
} from '../types/compiler';
import type { Node, Edge } from '@xyflow/react';

export class CompilerService {
  /**
   * Tokenize NeuroLang source code through Lexer API.
   */
  async analyzeLexer(source_code: string, timeoutMs: number = 10000): Promise<LexerAnalyzeResponse> {
    const baseUrl = apiClient.getBaseUrl();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(`${baseUrl}/api/v1/lexer/analyze`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        body: JSON.stringify({ source_code }),
        signal: controller.signal,
      });

      if (!response.ok) {
        let errorDetail = `Backend returned HTTP status ${response.status}: ${response.statusText}`;
        try {
          const errJson = await response.json();
          if (errJson.detail) {
            errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
          }
        } catch {
          // Response not JSON
        }
        throw new Error(errorDetail);
      }

      return (await response.json()) as LexerAnalyzeResponse;
    } catch (err: unknown) {
      if (err instanceof Error) {
        if (err.name === 'AbortError') {
          throw new Error(`Lexer analysis timed out after ${timeoutMs}ms.`);
        }
        if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
          throw new Error(`Unable to reach NeuroCompiler backend at ${baseUrl}. Ensure backend is running.`);
        }
        throw err;
      }
      throw new Error('An unexpected error occurred during lexical analysis.');
    } finally {
      clearTimeout(timer);
    }
  }

  /**
   * Parse NeuroLang source code into Abstract Syntax Tree (AST).
   */
  async parseAST(source_code: string, timeoutMs: number = 10000): Promise<ParserParseResponse> {
    const baseUrl = apiClient.getBaseUrl();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(`${baseUrl}/api/v1/parser/parse`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        body: JSON.stringify({ source_code }),
        signal: controller.signal,
      });

      if (!response.ok) {
        let errorDetail = `Backend returned HTTP status ${response.status}: ${response.statusText}`;
        try {
          const errJson = await response.json();
          if (errJson.detail) {
            errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
          }
        } catch {
          // Response not JSON
        }
        throw new Error(errorDetail);
      }

      return (await response.json()) as ParserParseResponse;
    } catch (err: unknown) {
      if (err instanceof Error) {
        if (err.name === 'AbortError') {
          throw new Error(`Parser analysis timed out after ${timeoutMs}ms.`);
        }
        if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
          throw new Error(`Unable to reach NeuroCompiler backend at ${baseUrl}. Ensure backend is running.`);
        }
        throw err;
      }
      throw new Error('An unexpected error occurred during AST parsing.');
    } finally {
      clearTimeout(timer);
    }
  }
  /**
   * Generate Three-Address Code (IR) from NeuroLang source.
   */
  async generateIR(source_code: string, timeoutMs: number = 10000): Promise<IRGenerateResponse> {
    const baseUrl = apiClient.getBaseUrl();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(`${baseUrl}/api/v1/ir/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({ source_code }),
        signal: controller.signal,
      });

      if (!response.ok) {
        let errorDetail = `Backend returned HTTP status ${response.status}: ${response.statusText}`;
        try {
          const errJson = await response.json();
          if (errJson.detail) errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
        } catch { /* not JSON */ }
        throw new Error(errorDetail);
      }

      return (await response.json()) as IRGenerateResponse;
    } catch (err: unknown) {
      if (err instanceof Error) {
        if (err.name === 'AbortError') throw new Error(`IR generation timed out after ${timeoutMs}ms.`);
        if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError'))
          throw new Error(`Unable to reach NeuroCompiler backend at ${baseUrl}. Ensure backend is running.`);
        throw err;
      }
      throw new Error('An unexpected error occurred during IR generation.');
    } finally {
      clearTimeout(timer);
    }
  }

  /**
   * Optimize NeuroLang IR at a given optimization level.
   */
  async optimizeIR(source_code: string, optimization_level: OptimizationLevel, timeoutMs: number = 12000): Promise<OptimizationResponse> {
    const baseUrl = apiClient.getBaseUrl();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(`${baseUrl}/api/v1/optimization/optimize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({ source_code, optimization_level }),
        signal: controller.signal,
      });

      if (!response.ok) {
        let errorDetail = `Backend returned HTTP status ${response.status}: ${response.statusText}`;
        try {
          const errJson = await response.json();
          if (errJson.detail) errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
        } catch { /* not JSON */ }
        throw new Error(errorDetail);
      }

      return (await response.json()) as OptimizationResponse;
    } catch (err: unknown) {
      if (err instanceof Error) {
        if (err.name === 'AbortError') throw new Error(`Optimization timed out after ${timeoutMs}ms.`);
        if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError'))
          throw new Error(`Unable to reach NeuroCompiler backend at ${baseUrl}. Ensure backend is running.`);
        throw err;
      }
      throw new Error('An unexpected error occurred during IR optimization.');
    } finally {
      clearTimeout(timer);
    }
  }

  /**
   * Generate NeuroVM bytecode from NeuroLang source at a given optimization level.
   */
  async generateBytecode(source_code: string, optimization_level: OptimizationLevel, timeoutMs: number = 12000): Promise<CodegenResponse> {
    const baseUrl = apiClient.getBaseUrl();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(`${baseUrl}/api/v1/codegen/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({ source_code, optimization_level }),
        signal: controller.signal,
      });

      if (!response.ok) {
        let errorDetail = `Backend returned HTTP status ${response.status}: ${response.statusText}`;
        try {
          const errJson = await response.json();
          if (errJson.detail) errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
        } catch { /* not JSON */ }
        throw new Error(errorDetail);
      }

      return (await response.json()) as CodegenResponse;
    } catch (err: unknown) {
      if (err instanceof Error) {
        if (err.name === 'AbortError') throw new Error(`Bytecode generation timed out after ${timeoutMs}ms.`);
        if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError'))
          throw new Error(`Unable to reach NeuroCompiler backend at ${baseUrl}. Ensure backend is running.`);
        throw err;
      }
      throw new Error('An unexpected error occurred during bytecode generation.');
    } finally {
      clearTimeout(timer);
    }
  }

  /**
   * Send NeuroLang source code to FastAPI backend for full pipeline compilation and execution.
   */
  async execute(request: VMExecuteRequest, timeoutMs: number = 15000): Promise<VMExecuteResponse> {
    const baseUrl = apiClient.getBaseUrl();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(`${baseUrl}/api/v1/vm/execute`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        body: JSON.stringify({
          source_code: request.source_code,
          optimization_level: request.optimization_level || 'O1',
          max_steps: request.max_steps || 100000,
          trace_enabled: request.trace_enabled || false,
          max_trace_steps: request.max_trace_steps || 1000,
          project_files: request.project_files,
          current_file: request.current_file,
          inputs: request.inputs,
          interactive: request.interactive ?? false,
        }),
        signal: controller.signal,
      });

      if (!response.ok) {
        let errorDetail = `Backend returned HTTP status ${response.status}: ${response.statusText}`;
        try {
          const errJson = await response.json();
          if (errJson.detail) {
            errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
          }
        } catch {
          // Response was not JSON
        }
        throw new Error(errorDetail);
      }

      const data = (await response.json()) as VMExecuteResponse;
      return data;
    } catch (err: unknown) {
      if (err instanceof Error) {
        if (err.name === 'AbortError') {
          throw new Error(`Compilation request timed out after ${timeoutMs}ms. Is the backend server running?`);
        }
        if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
          throw new Error(`Unable to reach NeuroCompiler backend at ${baseUrl}. Ensure the FastAPI server is running on port 8000.`);
        }
        throw err;
      }
      throw new Error('An unexpected network error occurred during compilation.');
    } finally {
      clearTimeout(timer);
    }
  }

  /**
   * Submit interactive user input for a paused lo() execution session.
   */
  async submitInput(session_id: string, value: string, timeoutMs: number = 30000): Promise<VMExecuteResponse> {
    const baseUrl = apiClient.getBaseUrl();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const response = await fetch(`${baseUrl}/api/v1/vm/input`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({ session_id, value }),
        signal: controller.signal,
      });
      if (!response.ok) {
        let errorDetail = `Backend returned HTTP status ${response.status}: ${response.statusText}`;
        try {
          const errJson = await response.json();
          if (errJson.detail) errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
        } catch { /* ignore */ }
        throw new Error(errorDetail);
      }
      return (await response.json()) as VMExecuteResponse;
    } finally {
      clearTimeout(timer);
    }
  }

  /**
   * Cancel a paused interactive execution session.
   */
  async cancelExecution(session_id: string): Promise<VMExecuteResponse> {
    const baseUrl = apiClient.getBaseUrl();
    const response = await fetch(`${baseUrl}/api/v1/vm/cancel`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      body: JSON.stringify({ session_id }),
    });
    if (!response.ok) {
      throw new Error(`Failed to cancel execution (${response.status})`);
    }
    return (await response.json()) as VMExecuteResponse;
  }

  /**
   * Perform semantic analysis and return symbol table + semantic errors.
   */
  async analyzeSemantics(
    source_code: string,
    project_files?: Record<string, string>,
    current_file?: string,
    timeoutMs: number = 10000
  ): Promise<SemanticAnalyzeResponse> {
    const baseUrl = apiClient.getBaseUrl();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const response = await fetch(`${baseUrl}/api/v1/semantic/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({ source_code, project_files, current_file }),
        signal: controller.signal,
      });
      if (!response.ok) {
        let errorDetail = `Backend returned HTTP status ${response.status}: ${response.statusText}`;
        try {
          const errJson = await response.json();
          if (errJson.detail) errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
        } catch { /* ignore */ }
        throw new Error(errorDetail);
      }
      return (await response.json()) as SemanticAnalyzeResponse;
    } finally {
      clearTimeout(timer);
    }
  }

  /**
   * Flatten diagnostics from all compiler pipeline stages into a unified list.
   */
  extractUnifiedDiagnostics(response: VMExecuteResponse): UnifiedDiagnosticItem[] {
    const list: UnifiedDiagnosticItem[] = [];

    if (!response.diagnostics) {
      return list;
    }

    // 1. Lexical errors
    for (const le of response.diagnostics.lexical_errors || []) {
      list.push({
        stage: 'lexer',
        code: le.code,
        message: le.message,
        line: le.line,
        column: le.column,
        severity: 'error',
        context: le.lexeme ? `Lexeme: '${le.lexeme}'` : undefined,
      });
    }

    // 2. Syntax errors
    for (const se of response.diagnostics.syntax_errors || []) {
      list.push({
        stage: 'parser',
        code: se.code,
        message: se.message,
        line: se.line,
        column: se.column,
        severity: 'error',
        context: se.actual_token ? `Found '${se.actual_token}', expected '${se.expected_token || ''}'` : undefined,
      });
    }

    // 3. Semantic errors
    for (const se of response.diagnostics.semantic_errors || []) {
      list.push({
        stage: 'semantic',
        code: se.code,
        message: se.message,
        line: se.line,
        column: se.column,
        severity: (se.severity as 'error' | 'warning' | 'info') || 'error',
        context: se.context,
      });
    }

    // 4. Codegen diagnostics
    for (const cd of response.diagnostics.codegen_diagnostics || []) {
      list.push({
        stage: 'codegen',
        code: cd.code,
        message: cd.message,
        line: cd.line,
        column: cd.column,
        severity: (cd.severity as 'error' | 'warning' | 'info') || 'error',
        context: cd.context,
      });
    }

    // 5. Runtime diagnostics
    for (const rd of response.diagnostics.runtime_diagnostics || []) {
      list.push({
        stage: 'runtime',
        code: rd.code,
        message: rd.message,
        line: rd.line,
        column: rd.column,
        severity: (rd.severity as 'error' | 'warning' | 'info') || 'error',
        context: rd.context || (rd.instruction_index ? `At bytecode index #${rd.instruction_index}` : undefined),
      });
    }

    return list;
  }

  /**
   * Request grounded AI diagnostic analysis from FastAPI backend.
   */
  async analyzeWithAI(payload: AIAnalyzeRequest, timeoutMs: number = 20000): Promise<AIAnalyzeResponse> {
    const baseUrl = apiClient.getBaseUrl();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(`${baseUrl}/api/v1/ai/analyze`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        body: JSON.stringify(payload),
        signal: controller.signal,
      });

      if (!response.ok) {
        let errorDetail = `Backend returned HTTP status ${response.status}: ${response.statusText}`;
        try {
          const errJson = await response.json();
          if (errJson.detail) {
            if (typeof errJson.detail === 'object' && errJson.detail.error?.message) {
              errorDetail = errJson.detail.error.message;
            } else if (typeof errJson.detail === 'string') {
              errorDetail = errJson.detail;
            } else {
              errorDetail = JSON.stringify(errJson.detail);
            }
          }
        } catch {
          // Response not JSON
        }
        throw new Error(errorDetail);
      }

      return (await response.json()) as AIAnalyzeResponse;
    } catch (err: unknown) {
      if (err instanceof Error) {
        if (err.name === 'AbortError') {
          throw new Error(`AI error analysis timed out after ${timeoutMs}ms.`);
        }
        if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
          throw new Error(`Unable to reach NeuroCompiler backend at ${baseUrl}. Ensure backend is running.`);
        }
        throw err;
      }
      throw new Error('An unexpected error occurred during AI error analysis.');
    } finally {
      clearTimeout(timer);
    }
  }

  /**
   * Convert an AST node hierarchy into visual nodes and edges for React Flow.
   */
  convertASTToReactFlow(ast: ASTNodeDict | null): { nodes: Node[]; edges: Edge[] } {
    if (!ast || typeof ast !== 'object' || !ast.node_type) {
      return { nodes: [], edges: [] };
    }

    interface InternalTreeNode {
      id: string;
      astNode: ASTNodeDict;
      edgeLabel?: string;
      children: InternalTreeNode[];
      width: number;
      x: number;
      y: number;
    }

    let nodeCounter = 0;

    // 1. Build child relationship tree
    const buildTree = (node: ASTNodeDict, edgeLabel?: string): InternalTreeNode => {
      nodeCounter++;
      const id = `ast-node-${nodeCounter}`;
      const children: InternalTreeNode[] = [];

      const rawChildren = this.extractASTChildren(node);
      for (const item of rawChildren) {
        if (item.child && typeof item.child === 'object' && item.child.node_type) {
          children.push(buildTree(item.child, item.label));
        }
      }

      // Compute bounding width
      const minNodeWidth = 150;
      const gap = 24;
      let totalChildrenWidth = 0;
      if (children.length > 0) {
        totalChildrenWidth = children.reduce((sum, c) => sum + c.width, 0) + (children.length - 1) * gap;
      }
      const width = Math.max(minNodeWidth, totalChildrenWidth);

      return {
        id,
        astNode: node,
        edgeLabel,
        children,
        width,
        x: 0,
        y: 0,
      };
    };

    const root = buildTree(ast);

    // 2. Assign coordinates
    const gap = 24;
    const verticalStep = 90;

    const assignPositions = (item: InternalTreeNode, xCenter: number, y: number) => {
      item.x = xCenter;
      item.y = y;

      if (item.children.length > 0) {
        const totalChildWidth =
          item.children.reduce((sum, c) => sum + c.width, 0) + (item.children.length - 1) * gap;
        let startLeft = xCenter - totalChildWidth / 2;

        for (const child of item.children) {
          const childCenter = startLeft + child.width / 2;
          assignPositions(child, childCenter, y + verticalStep);
          startLeft += child.width + gap;
        }
      }
    };

    assignPositions(root, 400, 20);

    // 3. Emit React Flow nodes and edges
    const flowNodes: Node[] = [];
    const flowEdges: Edge[] = [];

    const traverse = (item: InternalTreeNode) => {
      const { astNode, id, x, y } = item;
      const nodeType = astNode.node_type;
      const theme = this.getASTNodeTheme(nodeType);
      const label = this.formatASTNodeLabel(astNode);

      flowNodes.push({
        id,
        position: { x: Math.round(x - 75), y: Math.round(y) },
        data: {
          label,
          nodeType,
          astNode,
          line: astNode.line,
          column: astNode.column,
        },
        style: {
          background: theme.bg,
          color: theme.color,
          border: `1px solid ${theme.border}`,
          borderRadius: '8px',
          fontSize: '11px',
          fontWeight: 600,
          padding: '6px 12px',
          textAlign: 'center',
          minWidth: '150px',
          boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.3)',
          cursor: 'pointer',
        },
      });

      for (const child of item.children) {
        flowEdges.push({
          id: `e-${id}-${child.id}`,
          source: id,
          target: child.id,
          label: child.edgeLabel,
          labelStyle: { fill: '#94a3b8', fontSize: 10, fontWeight: 500 },
          labelBgStyle: { fill: '#0f172a', rx: 4, ry: 4 },
          style: { stroke: theme.border, strokeWidth: 1.5 },
          animated: false,
        });
        traverse(child);
      }
    };

    traverse(root);
    return { nodes: flowNodes, edges: flowEdges };
  }

  private extractASTChildren(node: ASTNodeDict): { label?: string; child: ASTNodeDict }[] {
    const list: { label?: string; child: ASTNodeDict }[] = [];

    switch (node.node_type) {
      case 'Program':
        if (Array.isArray(node.declarations)) {
          for (const d of node.declarations) list.push({ child: d });
        }
        break;

      case 'FunctionDeclaration':
        if (Array.isArray(node.parameters)) {
          for (const p of node.parameters) list.push({ label: 'param', child: p });
        }
        if (node.body) list.push({ label: 'body', child: node.body });
        break;

      case 'BlockStatement':
        if (Array.isArray(node.statements)) {
          for (const s of node.statements) list.push({ child: s });
        }
        break;

      case 'VariableDeclaration':
        if (node.initializer) list.push({ label: 'init', child: node.initializer });
        break;

      case 'IfStatement':
        if (node.condition) list.push({ label: 'cond', child: node.condition });
        if (node.then_branch) list.push({ label: 'then', child: node.then_branch });
        if (node.else_branch) list.push({ label: 'else', child: node.else_branch });
        break;

      case 'WhileStatement':
        if (node.condition) list.push({ label: 'cond', child: node.condition });
        if (node.body) list.push({ label: 'body', child: node.body });
        break;

      case 'ForStatement':
        if (node.init) list.push({ label: 'init', child: node.init });
        if (node.condition) list.push({ label: 'cond', child: node.condition });
        if (node.update) list.push({ label: 'step', child: node.update });
        if (node.body) list.push({ label: 'body', child: node.body });
        break;

      case 'ReturnStatement':
        if (node.value) list.push({ label: 'val', child: node.value });
        break;

      case 'PrintStatement':
        if (node.argument) list.push({ label: 'arg', child: node.argument });
        break;

      case 'ExpressionStatement':
        if (node.expression) list.push({ child: node.expression });
        break;

      case 'BinaryExpression':
        if (node.left) list.push({ label: 'L', child: node.left });
        if (node.right) list.push({ label: 'R', child: node.right });
        break;

      case 'UnaryExpression':
      case 'PostfixExpression':
        if (node.operand) list.push({ child: node.operand });
        break;

      case 'AssignmentExpression':
        if (node.target) list.push({ label: 'target', child: node.target });
        if (node.value) list.push({ label: 'val', child: node.value });
        break;

      case 'CallExpression':
        if (Array.isArray(node.arguments)) {
          for (const a of node.arguments) list.push({ child: a });
        }
        break;

      default:
        for (const [key, val] of Object.entries(node)) {
          if (['line', 'column', 'start_offset', 'end_offset', 'node_type'].includes(key)) continue;
          if (val && typeof val === 'object') {
            if (val.node_type) {
              list.push({ label: key, child: val });
            } else if (Array.isArray(val)) {
              for (const item of val) {
                if (item?.node_type) list.push({ label: key, child: item });
              }
            }
          }
        }
        break;
    }

    return list;
  }

  private formatASTNodeLabel(node: ASTNodeDict): string {
    switch (node.node_type) {
      case 'Program':
        return 'Program [Root]';
      case 'FunctionDeclaration':
        return `Func: ${node.return_type || 'void'} ${node.name}()`;
      case 'Parameter':
        return `Param: ${node.param_type} ${node.name}`;
      case 'BlockStatement':
        return `Block (${node.statements?.length ?? 0} stmts)`;
      case 'VariableDeclaration':
        return `Var: ${node.var_type} ${node.name}`;
      case 'BinaryExpression':
        return `BinaryExpr (${node.operator})`;
      case 'UnaryExpression':
        return `UnaryExpr (${node.operator})`;
      case 'PostfixExpression':
        return `PostfixExpr (${node.operator})`;
      case 'AssignmentExpression':
        return `Assign (${node.operator})`;
      case 'LiteralExpression':
        return `Literal: ${node.raw_lexeme ?? node.value} (${node.literal_type || 'val'})`;
      case 'IdentifierExpression':
        return `Ident: ${node.name}`;
      case 'IfStatement':
        return 'If Statement';
      case 'WhileStatement':
        return 'While Loop';
      case 'ForStatement':
        return 'For Loop';
      case 'ReturnStatement':
        return 'Return Statement';
      case 'PrintStatement':
        return 'Print Statement';
      case 'CallExpression':
        return `Call: ${node.callee}()`;
      case 'ExpressionStatement':
        return 'Expr Statement';
      default:
        return node.node_type;
    }
  }

  private getASTNodeTheme(nodeType: string): { bg: string; color: string; border: string } {
    switch (nodeType) {
      case 'Program':
        return { bg: '#1e1b4b', color: '#c7d2fe', border: '#6366f1' };
      case 'FunctionDeclaration':
        return { bg: '#0f172a', color: '#38bdf8', border: '#0284c7' };
      case 'BlockStatement':
        return { bg: '#0f172a', color: '#94a3b8', border: '#475569' };
      case 'VariableDeclaration':
        return { bg: '#064e3b', color: '#6ee7b7', border: '#059669' };
      case 'IfStatement':
      case 'WhileStatement':
      case 'ForStatement':
        return { bg: '#431407', color: '#fdba74', border: '#ea580c' };
      case 'ReturnStatement':
        return { bg: '#312e81', color: '#a5b4fc', border: '#4f46e5' };
      case 'PrintStatement':
        return { bg: '#134e4a', color: '#5eead4', border: '#0d9488' };
      case 'BinaryExpression':
      case 'UnaryExpression':
      case 'PostfixExpression':
        return { bg: '#3b0764', color: '#d8b4fe', border: '#9333ea' };
      case 'AssignmentExpression':
        return { bg: '#451a03', color: '#fcd34d', border: '#d97706' };
      case 'LiteralExpression':
        return { bg: '#1e293b', color: '#e2e8f0', border: '#64748b' };
      case 'IdentifierExpression':
        return { bg: '#172554', color: '#93c5fd', border: '#2563eb' };
      case 'CallExpression':
        return { bg: '#500724', color: '#f472b6', border: '#db2777' };
      default:
        return { bg: '#0f172a', color: '#cbd5e1', border: '#475569' };
    }
  }

  /**
   * Run an interactive debug session for NeuroVM bytecode execution.
   */
  async debugProgram(request: VMDebugRequest, timeoutMs: number = 15000): Promise<VMDebugResponse> {
    const baseUrl = apiClient.getBaseUrl();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(`${baseUrl}/api/v1/vm/debug`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        body: JSON.stringify(request),
        signal: controller.signal,
      });

      if (!response.ok) {
        let errorDetail = `Backend returned HTTP status ${response.status}: ${response.statusText}`;
        try {
          const errJson = await response.json();
          if (errJson.detail) {
            errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
          }
        } catch {
          // Response not JSON
        }
        throw new Error(errorDetail);
      }

      return (await response.json()) as VMDebugResponse;
    } catch (err: unknown) {
      if (err instanceof Error) {
        if (err.name === 'AbortError') {
          throw new Error(`NeuroVM debug session timed out after ${timeoutMs}ms.`);
        }
        if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
          throw new Error(`Unable to reach NeuroCompiler backend at ${baseUrl}. Ensure backend is running.`);
        }
        throw err;
      }
      throw new Error('An unexpected error occurred during debug execution.');
    } finally {
      clearTimeout(timer);
    }
  }

  // ── Multi-File Project & Learning APIs ─────────────────────────────────────

  async listProjects(): Promise<ProjectSummaryItem[]> {
    const baseUrl = apiClient.getBaseUrl();
    const res = await fetch(`${baseUrl}/api/v1/projects`, { headers: { Accept: 'application/json' } });
    if (!res.ok) throw new Error(`Failed to list projects: ${res.statusText}`);
    const data = await res.json();
    return (data.projects || []) as ProjectSummaryItem[];
  }

  async getProject(projectId: number): Promise<ProjectDetailItem> {
    const baseUrl = apiClient.getBaseUrl();
    const res = await fetch(`${baseUrl}/api/v1/projects/${projectId}`, { headers: { Accept: 'application/json' } });
    if (!res.ok) throw new Error(`Failed to load project: ${res.statusText}`);
    return (await res.json()) as ProjectDetailItem;
  }

  async createProject(name: string, description: string = '', files?: Record<string, string>): Promise<ProjectDetailItem> {
    const baseUrl = apiClient.getBaseUrl();
    const res = await fetch(`${baseUrl}/api/v1/projects`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ name, description, files }),
    });
    if (!res.ok) throw new Error(`Failed to create project: ${res.statusText}`);
    return (await res.json()) as ProjectDetailItem;
  }

  async saveProjectFile(projectId: number, path: string, content: string): Promise<ProjectFileItem> {
    const baseUrl = apiClient.getBaseUrl();
    const res = await fetch(`${baseUrl}/api/v1/projects/${projectId}/files`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ path, content }),
    });
    if (!res.ok) throw new Error(`Failed to save file: ${res.statusText}`);
    return (await res.json()) as ProjectFileItem;
  }

  async renameProjectFile(projectId: number, oldPath: string, newPath: string): Promise<ProjectFileItem> {
    const baseUrl = apiClient.getBaseUrl();
    const res = await fetch(`${baseUrl}/api/v1/projects/${projectId}/files/rename`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ old_path: oldPath, new_path: newPath }),
    });
    if (!res.ok) throw new Error(`Failed to rename file: ${res.statusText}`);
    return (await res.json()) as ProjectFileItem;
  }

  async deleteProjectFile(projectId: number, path: string): Promise<void> {
    const baseUrl = apiClient.getBaseUrl();
    const res = await fetch(`${baseUrl}/api/v1/projects/${projectId}/files?path=${encodeURIComponent(path)}`, {
      method: 'DELETE',
    });
    if (!res.ok) throw new Error(`Failed to delete file: ${res.statusText}`);
  }

  async getLearningProgress(): Promise<string[]> {
    const baseUrl = apiClient.getBaseUrl();
    const res = await fetch(`${baseUrl}/api/v1/projects/learning/progress`);
    if (!res.ok) return [];
    const data = await res.json();
    return (data.completed_topics || []) as string[];
  }

  async setLearningProgress(topicId: string, completed: boolean = true): Promise<string[]> {
    const baseUrl = apiClient.getBaseUrl();
    const res = await fetch(`${baseUrl}/api/v1/projects/learning/progress`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic_id: topicId, completed }),
    });
    if (!res.ok) return [];
    const data = await res.json();
    return (data.completed_topics || []) as string[];
  }

  /**
   * Fetch aggregated dashboard statistics calculated directly from the persistent database.
   */
  async getDashboardStats(): Promise<DashboardStats> {
    const baseUrl = apiClient.getBaseUrl();
    const response = await fetch(`${baseUrl}/api/v1/history/dashboard-stats`, {
      headers: { Accept: 'application/json' },
    });
    if (!response.ok) {
      throw new Error(`Failed to load dashboard statistics: ${response.statusText}`);
    }
    return (await response.json()) as DashboardStats;
  }

  /**
   * Save a compilation run into persistent session history.
   */
  async recordCompilation(payload: {
    source_code: string;
    optimization_level: string;
    compilation_success: boolean;
    execution_status: string;
    execution_time_ms: number;
    step_count: number;
    program_output: string[];
    output_text: string;
    diagnostic_count: number;
    diagnostics: any[];
  }): Promise<CompilationSessionItem> {
    const baseUrl = apiClient.getBaseUrl();
    const response = await fetch(`${baseUrl}/api/v1/history/compilations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(payload),
    });
    return (await response.json()) as CompilationSessionItem;
  }

  /**
   * Save an AI error analysis session into persistent session history.
   */
  async recordAISession(payload: {
    source_code: string;
    diagnostic_code: string;
    diagnostic_stage?: string;
    diagnostic_message?: string;
    diagnostic_line?: number | null;
    diagnostic_column?: number | null;
    explanation: string;
    root_cause: string;
    suggested_fix: string;
    suggested_code?: string | null;
    confidence?: string;
  }): Promise<AIDebugSessionItem> {
    const baseUrl = apiClient.getBaseUrl();
    const response = await fetch(`${baseUrl}/api/v1/history/ai-sessions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(payload),
    });
    return (await response.json()) as AIDebugSessionItem;
  }

  /**
   * Update the lifecycle state of an AI suggested fix.
   */
  async updateAIFixStatus(
    sessionId: number,
    payload: {
      status: string;
      verification_passed?: boolean;
      verification_diagnostics?: any[];
    }
  ): Promise<AIDebugSessionItem> {
    const baseUrl = apiClient.getBaseUrl();
    const response = await fetch(`${baseUrl}/api/v1/history/ai-sessions/${sessionId}/status`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(payload),
    });
    return (await response.json()) as AIDebugSessionItem;
  }
}

export const compilerService = new CompilerService();
