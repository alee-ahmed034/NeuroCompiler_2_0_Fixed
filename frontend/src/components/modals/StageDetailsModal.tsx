import React from 'react';
import { Modal } from '../common/Modal';
import { useStudio } from '../../context/StudioContext';
import { StatusBadge } from '../common/StatusBadge';
import {
  Layers,
  ArrowRight,
  FileInput,
  FileOutput,
  GitBranch,
  Calendar,
  CheckCircle2
} from 'lucide-react';

export const StageDetailsModal: React.FC = () => {
  const { selectedStage, setSelectedStage, setActivePage } = useStudio();

  if (!selectedStage) return null;

  const handleInspectInVisualizer = () => {
    setSelectedStage(null);
    setActivePage('visualizer');
  };

  return (
    <Modal
      isOpen={Boolean(selectedStage)}
      onClose={() => setSelectedStage(null)}
      title={`Stage ${selectedStage.stepNumber}: ${selectedStage.name}`}
      subtitle={selectedStage.role}
      icon={<Layers className="w-5 h-5 text-indigo-400" />}
      maxWidth="max-w-xl"
    >
      <div className="space-y-6 text-sm text-slate-300">
        {/* Status & Roadmap */}
        <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/70 border border-slate-800">
          <div className="flex items-center gap-2">
            <Calendar className="w-4 h-4 text-purple-400" />
            <span className="text-xs text-slate-400">Compiler Module:</span>
            <span className="text-xs font-semibold text-slate-200">
              {selectedStage.implementedInChunk}
            </span>
          </div>
          <StatusBadge
            status={selectedStage.statusLabel}
            variant={selectedStage.status === 'ready' ? 'success' : 'info'}
          />
        </div>

        {/* Input / Output Flow Card */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="p-3.5 rounded-xl bg-slate-950/50 border border-slate-800/80">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-400 mb-1.5">
              <FileInput className="w-4 h-4 text-cyan-400" />
              <span>Input Data Received</span>
            </div>
            <p className="text-xs text-slate-300 font-mono bg-slate-900/80 p-2 rounded border border-slate-800">
              {selectedStage.input}
            </p>
          </div>

          <div className="p-3.5 rounded-xl bg-slate-950/50 border border-slate-800/80">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-400 mb-1.5">
              <FileOutput className="w-4 h-4 text-emerald-400" />
              <span>Output Artifact Produced</span>
            </div>
            <p className="text-xs text-slate-300 font-mono bg-slate-900/80 p-2 rounded border border-slate-800">
              {selectedStage.output}
            </p>
          </div>
        </div>

        {/* Technical Subsystem Details */}
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2.5 flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4 text-indigo-400" />
            Engineering &amp; Algorithmic Details
          </h4>
          <ul className="space-y-2">
            {selectedStage.technicalDetails.map((item, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2.5 text-xs text-slate-300 p-2 rounded-lg bg-slate-950/40 border border-slate-800/60"
              >
                <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 mt-1.5 shrink-0" />
                <span className="leading-relaxed">{item}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Footer Actions */}
        <div className="pt-2 flex items-center justify-between border-t border-slate-800">
          <span className="text-[11px] text-slate-500">
            Interactive pipeline node inspection
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setSelectedStage(null)}
              className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-400 hover:text-slate-200 transition-colors cursor-pointer"
            >
              Close
            </button>
            <button
              onClick={handleInspectInVisualizer}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white shadow-md shadow-indigo-600/20 transition-all cursor-pointer"
            >
              <GitBranch className="w-3.5 h-3.5" />
              <span>Inspect in Visualizer</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    </Modal>
  );
};
