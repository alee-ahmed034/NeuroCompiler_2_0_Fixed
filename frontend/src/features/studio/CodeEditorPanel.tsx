import React, { useState, useRef, useEffect } from 'react';
import Editor from '@monaco-editor/react';
import { useStudio } from '../../context/StudioContext';
import { CODE_SAMPLES } from '../../utils/compilerData';
import {
  Code,
  FileCode,
  RotateCcw,
  Save,
  Check,
  ChevronDown,
  X,
  PanelLeft,
} from 'lucide-react';
import { Tooltip } from '../../components/common/Tooltip';

let monacoNeuroLangRegistered = false;

function registerNeuroLangMonaco(monaco: any) {
  if (monacoNeuroLangRegistered) return;
  monacoNeuroLangRegistered = true;

  monaco.languages.register({ id: 'neurolang', extensions: ['.nl'] });
  monaco.languages.setLanguageConfiguration('neurolang', {
    comments: { lineComment: '#' },
    brackets: [
      ['(', ')'],
      ['[', ']'],
    ],
    autoClosingPairs: [
      { open: '(', close: ')' },
      { open: '[', close: ']' },
      { open: '"', close: '"' },
      { open: "'", close: "'" },
    ],
    indentationRules: {
      increaseIndentPattern: /^.*:\s*(#.*)?$/,
      decreaseIndentPattern: /^\s*(warna|warna_agar)\b.*$/,
    },
  });

  monaco.languages.setMonarchTokensProvider('neurolang', {
    keywords: [
      'rakho', 'dikhao', 'lo', 'agar', 'warna', 'warna_agar',
      'jabtak', 'har', 'kaam', 'wapas', 'aur', 'ya', 'nahi',
      'shamil', 'roko', 'agla', 'guzro', 'mein',
    ],
    typeKeywords: ['adad', 'ashariya', 'matn', 'bool', 'fehrist', 'khaali'],
    literals: ['sach', 'jhoot', 'khaali'],
    tokenizer: {
      root: [
        [/#.*$/, 'comment'],
        [/"([^"\\]|\\.)*"/, 'string'],
        [/'([^'\\]|\\.)*'/, 'string'],
        [/\d+\.\d+/, 'number.float'],
        [/\d+/, 'number'],
        [/[a-zA-Z_]\w*/, {
          cases: {
            '@keywords': 'keyword',
            '@typeKeywords': 'type',
            '@literals': 'constant',
            '@default': 'identifier',
          },
        }],
        [/[()[\]:,.]/, 'delimiter'],
        [/[+\-*/%=<>!]+/, 'operator'],
      ],
    },
  });

  monaco.languages.registerCompletionItemProvider('neurolang', {
    provideCompletionItems: (model: any, position: any) => {
      const word = model.getWordUntilPosition(position);
      const range = {
        startLineNumber: position.lineNumber,
        endLineNumber: position.lineNumber,
        startColumn: word.startColumn,
        endColumn: word.endColumn,
      };
      const items = [
        { label: 'rakho', detail: 'Variable declaration', insertText: 'rakho ${1:name} = ${2:value}' },
        { label: 'dikhao', detail: 'Print output', insertText: 'dikhao(${1:expr})' },
        { label: 'lo', detail: 'Read input', insertText: 'lo("${1:Prompt: }")' },
        { label: 'agar', detail: 'If condition', insertText: 'agar ${1:condition}:\n    ${2:guzro}' },
        { label: 'warna_agar', detail: 'Else if condition', insertText: 'warna_agar ${1:condition}:\n    ${2:guzro}' },
        { label: 'warna', detail: 'Else branch', insertText: 'warna:\n    ${1:guzro}' },
        { label: 'jabtak', detail: 'While loop', insertText: 'jabtak ${1:condition}:\n    ${2:guzro}' },
        { label: 'har', detail: 'For loop', insertText: 'har ${1:item} mein ${2:range(1, 6)}:\n    ${3:dikhao(item)}' },
        { label: 'kaam', detail: 'Function definition', insertText: 'kaam ${1:name}(${2:args}):\n    ${3:wapas}' },
        { label: 'wapas', detail: 'Return value', insertText: 'wapas ${1:value}' },
        { label: 'shamil', detail: 'Import module', insertText: 'shamil ${1:module}' },
        { label: 'roko', detail: 'Break loop', insertText: 'roko' },
        { label: 'agla', detail: 'Continue loop', insertText: 'agla' },
        { label: 'guzro', detail: 'Pass / no-op', insertText: 'guzro' },
        { label: 'sach', detail: 'Boolean True', insertText: 'sach' },
        { label: 'jhoot', detail: 'Boolean False', insertText: 'jhoot' },
        { label: 'khaali', detail: 'Null literal / type', insertText: 'khaali' },
        { label: 'adad', detail: 'Integer type', insertText: 'adad' },
        { label: 'ashariya', detail: 'Float type', insertText: 'ashariya' },
        { label: 'matn', detail: 'String type', insertText: 'matn' },
        { label: 'bool', detail: 'Boolean type', insertText: 'bool' },
        { label: 'fehrist', detail: 'List type', insertText: 'fehrist' },
      ];
      return {
        suggestions: items.map((item) => ({
          label: item.label,
          kind: monaco.languages.CompletionItemKind.Keyword,
          documentation: item.detail,
          insertText: item.insertText,
          insertTextRules: monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet,
          range,
        })),
      };
    },
  });
}

export const CodeEditorPanel: React.FC = () => {
  const {
    code,
    setCode,
    activeFilename,
    openTabs,
    dirtyFiles,
    openFile,
    closeTab,
    closeOtherTabs,
    closeAllTabs,
    isExplorerOpen,
    toggleExplorer,
    isDirty,
    resetCode,
    saveCode,
    saveAllFiles,
    activeSampleId,
    loadSample,
    editorSettings,
    unifiedDiagnostics,
  } = useStudio();

  const [cursorPos, setCursorPos] = useState<{ line: number; col: number }>({ line: 1, col: 1 });
  const [isSampleDropdownOpen, setIsSampleDropdownOpen] = useState(false);
  const editorRef = useRef<any>(null);
  const monacoRef = useRef<any>(null);

  const handleEditorChange = (value: string | undefined) => {
    setCode(value ?? '');
  };

  const handleEditorDidMount = (editor: any, monaco: any) => {
    editorRef.current = editor;
    monacoRef.current = monaco;
    registerNeuroLangMonaco(monaco);
    editor.onDidChangeCursorPosition((e: any) => {
      setCursorPos({
        line: e.position.lineNumber,
        col: e.position.column,
      });
    });
  };

  useEffect(() => {
    if (!monacoRef.current || !editorRef.current) return;
    const model = editorRef.current.getModel();
    if (!model) return;

    if (!unifiedDiagnostics || unifiedDiagnostics.length === 0) {
      monacoRef.current.editor.setModelMarkers(model, 'neurolang', []);
      return;
    }

    const markers = unifiedDiagnostics
      .filter((d) => d.line !== undefined && d.line > 0)
      .map((d) => {
        const startCol = d.column || 1;
        const tokenSpan =
          d.start_offset !== undefined && d.end_offset !== undefined && d.end_offset > d.start_offset
            ? d.end_offset - d.start_offset
            : 1;
        return {
          startLineNumber: d.line!,
          startColumn: startCol,
          endLineNumber: d.line!,
          endColumn: startCol + Math.max(1, tokenSpan),
          message: `[${d.code}] ${d.message}`,
          severity:
            d.severity === 'warning'
              ? monacoRef.current.MarkerSeverity.Warning
              : monacoRef.current.MarkerSeverity.Error,
        };
      });

    monacoRef.current.editor.setModelMarkers(model, 'neurolang', markers);
  }, [unifiedDiagnostics]);

  return (
    <div className="flex-1 flex flex-col min-w-0 bg-slate-950 border border-slate-800/80 rounded-xl overflow-hidden shadow-xl">
      {/* Editor Tab & Toolbar Bar */}
      <div className="h-10 bg-slate-900 border-b border-slate-800 flex items-center justify-between px-2 select-none gap-2">
        {/* Left: Explorer toggle + Open File Tabs */}
        <div className="flex items-center gap-1 overflow-x-auto min-w-0 flex-1">
          <Tooltip content={isExplorerOpen ? 'Hide Explorer' : 'Show Explorer'} position="bottom">
            <button
              onClick={toggleExplorer}
              className="p-1.5 text-slate-400 hover:text-white hover:bg-slate-800 rounded transition-colors cursor-pointer shrink-0"
            >
              <PanelLeft className="w-3.5 h-3.5" />
            </button>
          </Tooltip>
          {(openTabs.length > 0 ? openTabs : [activeFilename]).map((tabPath) => {
            const isActive = tabPath === activeFilename;
            const tabDirty = Boolean(dirtyFiles[tabPath]) || (isActive && isDirty);
            return (
              <div
                key={tabPath}
                onClick={() => openFile(tabPath)}
                className={`group flex items-center gap-1.5 px-2.5 py-1.5 rounded-t-md text-xs font-mono cursor-pointer shrink-0 border-t border-x transition-colors ${
                  isActive
                    ? 'bg-slate-950 text-slate-100 border-slate-800'
                    : 'bg-slate-900/50 text-slate-400 border-transparent hover:text-slate-200 hover:bg-slate-800/60'
                }`}
              >
                <FileCode className={`w-3.5 h-3.5 ${isActive ? 'text-indigo-400' : 'text-slate-500'}`} />
                <span className="truncate max-w-[140px]">{tabPath}</span>
                {tabDirty && (
                  <span className="w-1.5 h-1.5 rounded-full bg-amber-400" title="Unsaved changes" />
                )}
                {openTabs.length > 1 && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      closeTab(tabPath);
                    }}
                    className="p-0.5 rounded hover:bg-slate-700 text-slate-500 hover:text-white"
                    title="Close tab"
                  >
                    <X className="w-3 h-3" />
                  </button>
                )}
              </div>
            );
          })}
          {openTabs.length > 1 && (
            <div className="flex items-center gap-1 pl-1 shrink-0">
              <button
                onClick={() => closeOtherTabs(activeFilename)}
                className="text-[10px] text-slate-500 hover:text-slate-300 px-1.5 py-0.5 rounded hover:bg-slate-800 cursor-pointer"
                title="Close Other Tabs"
              >
                Close Others
              </button>
              <button
                onClick={closeAllTabs}
                className="text-[10px] text-slate-500 hover:text-rose-300 px-1.5 py-0.5 rounded hover:bg-slate-800 cursor-pointer"
                title="Close All Tabs"
              >
                Close All
              </button>
            </div>
          )}
        </div>

        {/* Right: Quick Code Actions & Sample Templates */}
        <div className="flex items-center gap-2">
          {/* Sample Selector Dropdown */}
          <div className="relative">
            <button
              onClick={() => setIsSampleDropdownOpen((prev) => !prev)}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium border border-slate-700 transition-colors cursor-pointer"
            >
              <span>Template:</span>
              <span className="text-indigo-400 font-mono">
                {CODE_SAMPLES.find((s) => s.id === activeSampleId)?.title || 'Custom'}
              </span>
              <ChevronDown className="w-3 h-3 text-slate-400" />
            </button>

            {isSampleDropdownOpen && (
              <div
                className="absolute right-0 mt-1 w-56 bg-slate-900 border border-slate-700 rounded-lg shadow-2xl py-1 z-30 animate-in fade-in zoom-in-95"
                onMouseLeave={() => setIsSampleDropdownOpen(false)}
              >
                <div className="px-3 py-1 text-[10px] font-semibold text-slate-500 uppercase tracking-wider">
                  Sample Programs
                </div>
                {CODE_SAMPLES.map((sample) => (
                  <button
                    key={sample.id}
                    onClick={() => {
                      loadSample(sample.id);
                      setIsSampleDropdownOpen(false);
                    }}
                    className={`w-full text-left px-3 py-1.5 text-xs flex items-center justify-between hover:bg-slate-800 transition-colors cursor-pointer ${
                      activeSampleId === sample.id
                        ? 'text-indigo-400 font-medium bg-indigo-500/10'
                        : 'text-slate-300'
                    }`}
                  >
                    <span>{sample.title}</span>
                    {activeSampleId === sample.id && <Check className="w-3 h-3 text-indigo-400" />}
                  </button>
                ))}
              </div>
            )}
          </div>

          <Tooltip content="Reset code to current template" position="bottom">
            <button
              onClick={resetCode}
              className="p-1.5 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded transition-colors cursor-pointer"
              aria-label="Reset code"
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
          </Tooltip>

          <Tooltip content="Save Current File" position="bottom">
            <button
              onClick={saveCode}
              className="p-1.5 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded transition-colors cursor-pointer"
              aria-label="Save current file"
            >
              <Save className="w-3.5 h-3.5" />
            </button>
          </Tooltip>

          <Tooltip content="Save All Files" position="bottom">
            <button
              onClick={saveAllFiles}
              className="px-2 py-1 text-[11px] text-slate-300 hover:text-emerald-300 hover:bg-slate-800 rounded transition-colors cursor-pointer inline-flex items-center gap-1"
              aria-label="Save all files"
            >
              <Save className="w-3.5 h-3.5" />
              <span className="hidden xl:inline">Save All</span>
            </button>
          </Tooltip>
        </div>
      </div>

      {/* Monaco Editor Container */}
      <div className="flex-1 min-h-[300px] relative">
        <Editor
          height="100%"
          language="neurolang"
          value={code}
          theme="vs-dark"
          onChange={handleEditorChange}
          onMount={handleEditorDidMount}
          options={{
            fontSize: editorSettings.fontSize,
            tabSize: editorSettings.tabSize,
            minimap: { enabled: editorSettings.minimap },
            lineNumbers: editorSettings.lineNumbers ? 'on' : 'off',
            wordWrap: editorSettings.wordWrap ? 'on' : 'off',
            scrollBeyondLastLine: false,
            automaticLayout: true,
            renderLineHighlight: 'all',
            fontFamily: 'Consolas, "Fira Code", monospace',
            cursorBlinking: 'smooth',
            smoothScrolling: true,
            padding: { top: 12, bottom: 12 },
          }}
          loading={
            <div className="h-full flex items-center justify-center text-xs text-slate-500">
              Initializing Monaco Editor...
            </div>
          }
        />
      </div>

      {/* Editor Status Bar */}
      <div className="h-6 bg-slate-900/90 border-t border-slate-800/80 px-3 flex items-center justify-between text-[11px] text-slate-400 select-none">
        <div className="flex items-center gap-4">
          <span className="flex items-center gap-1 font-mono">
            Ln {cursorPos.line}, Col {cursorPos.col}
          </span>
          <span className="hidden sm:inline">Spaces: {editorSettings.tabSize}</span>
          <span className="hidden sm:inline">UTF-8</span>
        </div>

        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1 text-indigo-400">
            <Code className="w-3 h-3" />
            NeuroLang Mode
          </span>
          <span className="text-slate-600">|</span>
          <span className="text-slate-400">Ready</span>
        </div>
      </div>
    </div>
  );
};
