import React, { useState } from 'react';
import { Modal } from '../common/Modal';
import { useStudio } from '../../context/StudioContext';
import { CODE_SAMPLES } from '../../utils/compilerData';
import { FileCode, Plus, Sparkles, ArrowRight } from 'lucide-react';

export const NewProjectModal: React.FC = () => {
  const {
    isNewProjectOpen,
    setIsNewProjectOpen,
    loadSample,
    setCode,
    setActiveFilename,
    setActivePage,
    addNotification,
  } = useStudio();

  const [selectedTemplate, setSelectedTemplate] = useState<string>('starter');
  const [customFilename, setCustomFilename] = useState<string>('main.nl');

  const handleCreate = () => {
    if (selectedTemplate === 'blank') {
      setCode('// NeuroLang Blank Program\nint main() {\n    return 0;\n}\n');
      setActiveFilename(customFilename || 'main.nl');
      addNotification('info', 'Blank Buffer Initialized', `Created empty file ${customFilename}.`);
    } else {
      const sample = CODE_SAMPLES.find((s) => s.id === selectedTemplate);
      if (sample) {
        loadSample(sample.id);
        if (customFilename && customFilename !== sample.filename) {
          setActiveFilename(customFilename);
        }
      }
    }
    setIsNewProjectOpen(false);
    setActivePage('studio');
  };

  return (
    <Modal
      isOpen={isNewProjectOpen}
      onClose={() => setIsNewProjectOpen(false)}
      title="Create New Project / Template"
      subtitle="Select a starter template to explore compilation stages and educational language constructs."
      icon={<FileCode className="w-5 h-5" />}
      maxWidth="max-w-2xl"
    >
      <div className="space-y-6 text-sm">
        {/* Filename Input */}
        <div>
          <label className="block text-xs font-medium text-slate-300 mb-1.5">File Name</label>
          <div className="flex items-center gap-2">
            <input
              type="text"
              value={customFilename}
              onChange={(e) => setCustomFilename(e.target.value)}
              placeholder="main.nl"
              className="flex-1 bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200 font-mono focus:outline-none focus:border-indigo-500"
            />
            <span className="text-xs text-slate-500 font-mono">.nl</span>
          </div>
        </div>

        {/* Templates Selection */}
        <div>
          <label className="block text-xs font-medium text-slate-300 mb-2.5">
            Choose Starter Template
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {/* Blank Option */}
            <div
              onClick={() => {
                setSelectedTemplate('blank');
                setCustomFilename('untitled.nl');
              }}
              className={`p-3.5 rounded-xl border transition-all cursor-pointer ${
                selectedTemplate === 'blank'
                  ? 'bg-indigo-600/15 border-indigo-500 text-white shadow-sm shadow-indigo-500/20'
                  : 'bg-slate-950/60 border-slate-800 text-slate-300 hover:border-slate-700'
              }`}
            >
              <div className="flex items-center gap-2 mb-1">
                <Plus className="w-4 h-4 text-indigo-400" />
                <span className="font-semibold text-xs text-slate-200">Empty NeuroLang File</span>
              </div>
              <p className="text-[11px] text-slate-400 leading-normal">
                Minimal main() skeleton without any predefined logic.
              </p>
            </div>

            {/* Predefined Samples */}
            {CODE_SAMPLES.map((sample) => (
              <div
                key={sample.id}
                onClick={() => {
                  setSelectedTemplate(sample.id);
                  setCustomFilename(sample.filename);
                }}
                className={`p-3.5 rounded-xl border transition-all cursor-pointer ${
                  selectedTemplate === sample.id
                    ? 'bg-indigo-600/15 border-indigo-500 text-white shadow-sm shadow-indigo-500/20'
                    : 'bg-slate-950/60 border-slate-800 text-slate-300 hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="font-semibold text-xs text-slate-200">{sample.title}</span>
                  <span className="text-[10px] text-indigo-400 bg-indigo-500/10 px-1.5 py-0.5 rounded">
                    {sample.category}
                  </span>
                </div>
                <p className="text-[11px] text-slate-400 leading-normal line-clamp-2">
                  {sample.description}
                </p>
              </div>
            ))}
          </div>
        </div>

        {/* Action Controls */}
        <div className="pt-2 flex items-center justify-between border-t border-slate-800">
          <span className="text-xs text-slate-500 flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
            Loads directly into Monaco Code Editor
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setIsNewProjectOpen(false)}
              className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-400 hover:text-slate-200 transition-colors cursor-pointer"
            >
              Cancel
            </button>
            <button
              onClick={handleCreate}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white shadow-md shadow-indigo-600/20 transition-all cursor-pointer"
            >
              <span>Load Into Editor</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    </Modal>
  );
};
