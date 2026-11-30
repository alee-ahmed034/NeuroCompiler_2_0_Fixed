import React, { useState, useMemo } from 'react';
import {
  Folder,
  FolderOpen,
  FileCode2,
  FilePlus,
  FolderPlus,
  Save,
  Search,
  Trash2,
  Edit3,
  ChevronRight,
  ChevronDown,
  Plus,
} from 'lucide-react';
import { useStudio } from '../../context/StudioContext';

export const ProjectExplorer: React.FC = () => {
  const {
    isExplorerOpen,
    projects,
    activeProjectId,
    activeProjectName,
    projectFiles,
    activeFilename,
    dirtyFiles,
    openFile,
    createNewFile,
    renameFile,
    deleteFile,
    saveAllFiles,
    selectProject,
    createNewProject,
  } = useStudio();

  const [searchQuery, setSearchQuery] = useState('');
  const [expandedFolders, setExpandedFolders] = useState<Record<string, boolean>>({ modules: true });
  const [newFilePrompt, setNewFilePrompt] = useState(false);
  const [newFileName, setNewFileName] = useState('');
  const [newProjPrompt, setNewProjPrompt] = useState(false);
  const [newProjName, setNewProjName] = useState('');
  const [renamingPath, setRenamingPath] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState('');

  const { rootFiles, folders } = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const paths = Object.keys(projectFiles).sort();
    const filtered = q ? paths.filter((p) => p.toLowerCase().includes(q)) : paths;
    const roots: string[] = [];
    const folderMap: Record<string, string[]> = {};

    for (const p of filtered) {
      const idx = p.indexOf('/');
      if (idx === -1) {
        roots.push(p);
      } else {
        const dir = p.slice(0, idx);
        if (!folderMap[dir]) folderMap[dir] = [];
        folderMap[dir].push(p);
      }
    }
    return { rootFiles: roots, folders: folderMap };
  }, [projectFiles, searchQuery]);

  if (!isExplorerOpen) return null;

  const handleCreateFile = async (e: React.FormEvent) => {
    e.preventDefault();
    const clean = newFileName.trim();
    if (!clean) return;
    const finalName = clean.endsWith('.nl') ? clean : `${clean}.nl`;
    await createNewFile(finalName);
    setNewFileName('');
    setNewFilePrompt(false);
  };

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    const clean = newProjName.trim();
    if (!clean) return;
    await createNewProject(clean);
    setNewProjName('');
    setNewProjPrompt(false);
  };

  const handleRenameSubmit = async (oldPath: string) => {
    const clean = renameValue.trim();
    if (clean && clean !== oldPath) {
      await renameFile(oldPath, clean.endsWith('.nl') ? clean : `${clean}.nl`);
    }
    setRenamingPath(null);
  };

  const renderFileRow = (path: string, displayName: string, indent: boolean = false) => {
    const isActive = activeFilename === path;
    const isDirty = Boolean(dirtyFiles[path]);

    if (renamingPath === path) {
      return (
        <div key={path} className={`px-2 py-1 ${indent ? 'pl-6' : ''}`}>
          <input
            autoFocus
            value={renameValue}
            onChange={(e) => setRenameValue(e.target.value)}
            onBlur={() => handleRenameSubmit(path)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') handleRenameSubmit(path);
              if (e.key === 'Escape') setRenamingPath(null);
            }}
            className="w-full bg-slate-900 text-xs text-slate-100 px-1.5 py-0.5 rounded border border-indigo-500 outline-none"
          />
        </div>
      );
    }

    return (
      <div
        key={path}
        onClick={() => openFile(path)}
        className={`group flex items-center justify-between px-2 py-1.5 rounded-md text-xs cursor-pointer transition-colors ${
          indent ? 'pl-6' : ''
        } ${
          isActive
            ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30 font-medium'
            : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/80 border border-transparent'
        }`}
      >
        <div className="flex items-center gap-1.5 min-w-0">
          <FileCode2 className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
          <span className="truncate font-mono text-[11px]">{displayName}</span>
          {isDirty && <span className="w-1.5 h-1.5 rounded-full bg-amber-400 shrink-0" title="Unsaved changes" />}
        </div>

        <div className="hidden group-hover:flex items-center gap-1 shrink-0">
          <button
            onClick={(e) => {
              e.stopPropagation();
              setRenamingPath(path);
              setRenameValue(path);
            }}
            className="p-0.5 text-slate-400 hover:text-white rounded"
            title="Rename file"
          >
            <Edit3 className="w-3 h-3" />
          </button>
          {Object.keys(projectFiles).length > 1 && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                deleteFile(path);
              }}
              className="p-0.5 text-slate-400 hover:text-rose-400 rounded"
              title="Delete file"
            >
              <Trash2 className="w-3 h-3" />
            </button>
          )}
        </div>
      </div>
    );
  };

  return (
    <aside className="w-56 lg:w-60 bg-slate-950 border border-slate-800/80 rounded-xl flex flex-col overflow-hidden shadow-xl select-none shrink-0">
      {/* Explorer Header */}
      <div className="h-10 bg-slate-900 border-b border-slate-800 px-3 flex items-center justify-between">
        <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300 truncate">
          Project Explorer
        </span>
        <div className="flex items-center gap-1">
          <button
            onClick={() => {
              setNewFilePrompt((v) => !v);
              setNewFileName('');
            }}
            className="p-1 text-slate-400 hover:text-white hover:bg-slate-800 rounded transition-colors cursor-pointer"
            title="New .nl File"
          >
            <FilePlus className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => {
              setNewFilePrompt(true);
              setNewFileName('modules/');
            }}
            className="p-1 text-slate-400 hover:text-white hover:bg-slate-800 rounded transition-colors cursor-pointer"
            title="New File in Folder"
          >
            <FolderPlus className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={saveAllFiles}
            className="p-1 text-slate-400 hover:text-emerald-400 hover:bg-slate-800 rounded transition-colors cursor-pointer"
            title="Save All Files"
          >
            <Save className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Project Switcher */}
      <div className="p-2 border-b border-slate-800/70 space-y-1.5 bg-slate-900/40">
        <div className="flex items-center gap-1">
          <select
            value={activeProjectId ?? ''}
            onChange={(e) => {
              const id = Number(e.target.value);
              if (id) selectProject(id);
            }}
            className="flex-1 bg-slate-900 text-xs text-slate-200 px-2 py-1 rounded border border-slate-800 outline-none truncate"
          >
            {projects.length === 0 ? (
              <option value="">{activeProjectName}</option>
            ) : (
              projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.file_count})
                </option>
              ))
            )}
          </select>
          <button
            onClick={() => setNewProjPrompt((v) => !v)}
            className="p-1.5 bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-300 border border-indigo-500/30 rounded cursor-pointer"
            title="Create New Project"
          >
            <Plus className="w-3 h-3" />
          </button>
        </div>

        {newProjPrompt && (
          <form onSubmit={handleCreateProject} className="flex gap-1">
            <input
              autoFocus
              placeholder="Project name..."
              value={newProjName}
              onChange={(e) => setNewProjName(e.target.value)}
              className="flex-1 bg-slate-950 text-xs text-slate-200 px-2 py-1 rounded border border-indigo-500 outline-none"
            />
            <button type="submit" className="px-2 py-1 bg-indigo-600 text-white text-[10px] rounded cursor-pointer">
              Add
            </button>
          </form>
        )}

        {/* Search Files */}
        <div className="relative">
          <Search className="w-3 h-3 text-slate-500 absolute left-2 top-2" />
          <input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search files..."
            className="w-full bg-slate-950 text-[11px] text-slate-300 pl-6 pr-2 py-1 rounded border border-slate-800 focus:border-indigo-500 outline-none"
          />
        </div>
      </div>

      {/* New File Prompt */}
      {newFilePrompt && (
        <form onSubmit={handleCreateFile} className="p-2 border-b border-slate-800 bg-slate-900/60 flex gap-1">
          <input
            autoFocus
            placeholder="filename.nl"
            value={newFileName}
            onChange={(e) => setNewFileName(e.target.value)}
            className="flex-1 bg-slate-950 text-xs text-slate-200 px-2 py-1 rounded border border-cyan-500 outline-none font-mono"
          />
          <button type="submit" className="px-2 py-1 bg-cyan-600 text-white text-[10px] rounded cursor-pointer">
            OK
          </button>
        </form>
      )}

      {/* Project Tree */}
      <div className="flex-1 overflow-y-auto p-1.5 space-y-0.5">
        {Object.entries(folders).map(([dir, files]) => {
          const isOpen = expandedFolders[dir] ?? true;
          return (
            <div key={dir}>
              <div
                onClick={() => setExpandedFolders((prev) => ({ ...prev, [dir]: !isOpen }))}
                className="flex items-center gap-1.5 px-2 py-1 rounded-md text-xs text-slate-300 hover:bg-slate-900 cursor-pointer"
              >
                {isOpen ? (
                  <ChevronDown className="w-3 h-3 text-slate-500" />
                ) : (
                  <ChevronRight className="w-3 h-3 text-slate-500" />
                )}
                {isOpen ? (
                  <FolderOpen className="w-3.5 h-3.5 text-amber-400" />
                ) : (
                  <Folder className="w-3.5 h-3.5 text-amber-400" />
                )}
                <span className="font-mono text-[11px] truncate">{dir}</span>
              </div>
              {isOpen && files.map((f) => renderFileRow(f, f.slice(dir.length + 1), true))}
            </div>
          );
        })}
        {rootFiles.map((f) => renderFileRow(f, f, false))}
      </div>
    </aside>
  );
};
