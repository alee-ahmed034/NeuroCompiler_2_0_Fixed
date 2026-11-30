import React from 'react';
import { ProjectExplorer } from './ProjectExplorer';
import { CodeEditorPanel } from './CodeEditorPanel';
import { CompilerPipeline } from './CompilerPipeline';
import { AIAssistantPanel } from './AIAssistantPanel';
import { DiagnosticsPanel } from './DiagnosticsPanel';

export const CompilerStudio: React.FC = () => {
  return (
    <div className="h-full flex flex-col gap-3 p-3 overflow-hidden">
      {/* 1. Connected Compiler Pipeline Stages Bar */}
      <CompilerPipeline />

      {/* 2. Middle Row: Project Explorer + Multi-Tab Monaco Editor + AI Assistant Panel */}
      <div className="flex-1 flex flex-col lg:flex-row gap-3 min-h-0 overflow-hidden">
        <ProjectExplorer />
        <CodeEditorPanel />
        <AIAssistantPanel />
      </div>

      {/* 3. Bottom Row: Diagnostics & Console Panel */}
      <DiagnosticsPanel />
    </div>
  );
};
