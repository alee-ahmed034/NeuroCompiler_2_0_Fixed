import React, { useState, useMemo } from 'react';
import { BookOpen, Search, Play, AlertTriangle, CheckCircle2, HelpCircle } from 'lucide-react';
import { NEUROLANG_DOC_TOPICS } from '../../data/neurolangDocs';
import { useStudio } from '../../context/StudioContext';

export const DocumentationPage: React.FC = () => {
  const { setCode, setActivePage } = useStudio();
  const [selectedId, setSelectedId] = useState<string>(NEUROLANG_DOC_TOPICS[0].id);
  const [search, setSearch] = useState<string>('');

  const filteredTopics = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return NEUROLANG_DOC_TOPICS;
    return NEUROLANG_DOC_TOPICS.filter(
      (t) =>
        t.title.toLowerCase().includes(q) ||
        t.category.toLowerCase().includes(q) ||
        t.summary.toLowerCase().includes(q) ||
        t.syntax.toLowerCase().includes(q)
    );
  }, [search]);

  const activeTopic =
    NEUROLANG_DOC_TOPICS.find((t) => t.id === selectedId) || NEUROLANG_DOC_TOPICS[0];

  const handleLoadExample = (code: string) => {
    setCode(code);
    setActivePage('studio');
  };

  return (
    <div className="h-full flex overflow-hidden bg-slate-950">
      {/* Searchable Documentation Sidebar */}
      <aside className="w-72 border-r border-slate-800 bg-slate-900/40 flex flex-col shrink-0">
        <div className="p-4 border-b border-slate-800 space-y-3">
          <div className="flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-indigo-400" />
            <div>
              <h2 className="text-sm font-bold text-white">NeuroLang 2.0 Docs</h2>
              <p className="text-[11px] text-slate-400">Official Language Reference (37 Topics)</p>
            </div>
          </div>

          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-500 absolute left-2.5 top-2.5" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search keywords, syntax..."
              className="w-full bg-slate-950 text-xs text-slate-200 pl-8 pr-3 py-2 rounded-lg border border-slate-800 focus:border-indigo-500 outline-none"
            />
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-2 space-y-0.5">
          {filteredTopics.map((topic) => {
            const isActive = topic.id === activeTopic.id;
            return (
              <button
                key={topic.id}
                onClick={() => setSelectedId(topic.id)}
                className={`w-full text-left px-3 py-2 rounded-lg text-xs transition-colors cursor-pointer flex items-center gap-2 ${
                  isActive
                    ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30 font-semibold'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60 border border-transparent'
                }`}
              >
                <span className="text-[10px] font-mono text-slate-500 w-5 shrink-0">{topic.number}.</span>
                <span className="truncate">{topic.title}</span>
              </button>
            );
          })}
        </div>
      </aside>

      {/* Topic Content */}
      <main className="flex-1 overflow-y-auto p-6 lg:p-8">
        <div className="max-w-3xl mx-auto space-y-6">
          <div className="space-y-2 border-b border-slate-800 pb-4">
            <span className="text-[11px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/30">
              {activeTopic.category} &bull; Topic {activeTopic.number} of 37
            </span>
            <h1 className="text-2xl font-bold text-white">{activeTopic.title}</h1>
            {activeTopic.urduMeaning && (
              <p className="text-xs text-amber-300/90 font-medium">
                Roman Urdu: {activeTopic.urduMeaning}
              </p>
            )}
            <p className="text-sm text-slate-300 leading-relaxed">{activeTopic.summary}</p>
          </div>

          <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Syntax</h3>
            <pre className="text-xs font-mono text-cyan-300 bg-slate-950 p-3 rounded-lg border border-slate-800 overflow-x-auto">
              {activeTopic.syntax}
            </pre>
          </div>

          <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-emerald-400 flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4" />
                <span>Working Example</span>
              </h3>
              <button
                onClick={() => handleLoadExample(activeTopic.example)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white cursor-pointer transition-colors"
              >
                <Play className="w-3.5 h-3.5" />
                <span>Try in Compiler Studio</span>
              </button>
            </div>
            <pre className="text-xs font-mono text-slate-200 bg-slate-950 p-3 rounded-lg border border-slate-800 overflow-x-auto">
              {activeTopic.example}
            </pre>
            <div className="text-xs">
              <span className="text-slate-400 font-semibold">Expected Output:</span>
              <pre className="mt-1 font-mono text-emerald-300 bg-slate-950/70 p-2 rounded border border-slate-800">
                {activeTopic.expectedOutput}
              </pre>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl bg-rose-500/5 border border-rose-500/20 space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-rose-400 flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4" />
                <span>Common Mistake &amp; Error</span>
              </h3>
              <pre className="text-xs font-mono text-rose-200 bg-slate-950 p-2.5 rounded border border-slate-800 overflow-x-auto">
                {activeTopic.commonMistake}
              </pre>
              <p className="text-xs text-slate-300 leading-relaxed">{activeTopic.errorExplanation}</p>
            </div>

            <div className="p-4 rounded-xl bg-indigo-500/5 border border-indigo-500/20 space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-indigo-300 flex items-center gap-1.5">
                <HelpCircle className="w-4 h-4" />
                <span>Practice Exercise</span>
              </h3>
              <p className="text-xs text-slate-300 leading-relaxed">{activeTopic.exercise}</p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};
