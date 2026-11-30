import React from 'react';
import { Modal } from '../common/Modal';
import { useStudio } from '../../context/StudioContext';
import { Settings, Sliders, Type, Database } from 'lucide-react';
import { apiClient } from '../../services/api';

export const SettingsModal: React.FC = () => {
  const { isSettingsOpen, setIsSettingsOpen, editorSettings, updateEditorSettings, addNotification } =
    useStudio();

  const handleSave = () => {
    setIsSettingsOpen(false);
    addNotification('success', 'Settings Applied', 'Editor preferences updated.');
  };

  return (
    <Modal
      isOpen={isSettingsOpen}
      onClose={() => setIsSettingsOpen(false)}
      title="Studio & Editor Preferences"
      subtitle="Configure editor rendering, formatting, and backend compiler endpoints."
      icon={<Settings className="w-5 h-5" />}
      maxWidth="max-w-lg"
    >
      <div className="space-y-6 text-sm text-slate-300">
        {/* Editor Layout & Typography */}
        <div className="space-y-3">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
            <Type className="w-4 h-4 text-indigo-400" />
            Editor Typography & Layout
          </h4>
          <div className="grid grid-cols-2 gap-3">
            <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <label className="block text-xs text-slate-400 mb-1.5 font-medium">Font Size</label>
              <select
                value={editorSettings.fontSize}
                onChange={(e) => updateEditorSettings({ fontSize: Number(e.target.value) })}
                className="w-full bg-slate-900 border border-slate-700 rounded-md px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 cursor-pointer"
              >
                <option value={12}>12 px — Compact</option>
                <option value={14}>14 px — Standard</option>
                <option value={16}>16 px — Medium</option>
                <option value={18}>18 px — Large</option>
              </select>
            </div>

            <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <label className="block text-xs text-slate-400 mb-1.5 font-medium">Tab Size</label>
              <select
                value={editorSettings.tabSize}
                onChange={(e) => updateEditorSettings({ tabSize: Number(e.target.value) })}
                className="w-full bg-slate-900 border border-slate-700 rounded-md px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 cursor-pointer"
              >
                <option value={2}>2 spaces</option>
                <option value={4}>4 spaces</option>
              </select>
            </div>
          </div>
        </div>

        {/* Display Toggles */}
        <div className="space-y-3">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
            <Sliders className="w-4 h-4 text-purple-400" />
            Visual Elements
          </h4>
          <div className="space-y-2 bg-slate-950/60 p-3 rounded-lg border border-slate-800">
            <label className="flex items-center justify-between cursor-pointer">
              <span className="text-xs text-slate-300">Code Minimap</span>
              <input
                type="checkbox"
                checked={editorSettings.minimap}
                onChange={(e) => updateEditorSettings({ minimap: e.target.checked })}
                className="w-4 h-4 rounded text-indigo-600 bg-slate-900 border-slate-700 focus:ring-indigo-500 cursor-pointer"
              />
            </label>

            <label className="flex items-center justify-between cursor-pointer pt-2 border-t border-slate-800/80">
              <span className="text-xs text-slate-300">Line Numbers</span>
              <input
                type="checkbox"
                checked={editorSettings.lineNumbers}
                onChange={(e) => updateEditorSettings({ lineNumbers: e.target.checked })}
                className="w-4 h-4 rounded text-indigo-600 bg-slate-900 border-slate-700 focus:ring-indigo-500 cursor-pointer"
              />
            </label>

            <label className="flex items-center justify-between cursor-pointer pt-2 border-t border-slate-800/80">
              <span className="text-xs text-slate-300">Word Wrap</span>
              <input
                type="checkbox"
                checked={editorSettings.wordWrap}
                onChange={(e) => updateEditorSettings({ wordWrap: e.target.checked })}
                className="w-4 h-4 rounded text-indigo-600 bg-slate-900 border-slate-700 focus:ring-indigo-500 cursor-pointer"
              />
            </label>
          </div>
        </div>

        {/* Backend Endpoint Info */}
        <div className="space-y-3">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
            <Database className="w-4 h-4 text-emerald-400" />
            Compiler Service Endpoint
          </h4>
          <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1.5">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-400">Target Backend:</span>
              <code className="text-indigo-300 font-mono bg-slate-900 px-2 py-0.5 rounded">
                {apiClient.getBaseUrl()}
              </code>
            </div>
            <p className="text-[11px] text-slate-500 leading-normal">
              Configured via <code className="text-slate-400">VITE_API_BASE_URL</code> in frontend environment.
            </p>
          </div>
        </div>

        {/* Action Button */}
        <div className="pt-2 flex justify-end">
          <button
            onClick={handleSave}
            className="px-4 py-2 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white shadow-md shadow-indigo-600/20 transition-all cursor-pointer"
          >
            Save Preferences
          </button>
        </div>
      </div>
    </Modal>
  );
};
