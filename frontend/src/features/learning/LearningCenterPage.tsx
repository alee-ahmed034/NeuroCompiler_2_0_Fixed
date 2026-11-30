import React, { useState, useEffect, useMemo } from 'react';
import {
  GraduationCap,
  Play,
  Search,
  CheckCircle2,
  Circle,
  BookOpen,
  Code2,
  Award,
  Check,
  XCircle,
  Loader2,
  RotateCcw,
} from 'lucide-react';
import { CODE_SAMPLES } from '../../utils/compilerData';
import { useStudio } from '../../context/StudioContext';
import { compilerService } from '../../services/compiler';

interface PracticeExercise {
  id: string;
  level: 'Beginner' | 'Intermediate' | 'Advanced';
  title: string;
  prompt: string;
  starterCode: string;
  solutionCode: string;
  expectedOutput: string[];
  /** Optional extra behavioral test harness appended during validation */
  verificationHarness?: string;
  expectedHarnessOutput?: string[];
  hint: string;
}

const EXERCISES: PracticeExercise[] = [
  {
    id: 'ex-hello',
    level: 'Beginner',
    title: 'Greeting & Variables',
    prompt: 'Declare rakho naam = "Ali" and rakho shehar = "Karachi", then print "Salam Ali from Karachi" using dikhao().',
    starterCode: 'rakho naam = "Ali"\nrakho shehar = "Karachi"\n# TODO: Print "Salam Ali from Karachi" using dikhao() and +\n',
    solutionCode: 'rakho naam = "Ali"\nrakho shehar = "Karachi"\ndikhao("Salam " + naam + " from " + shehar)\n',
    expectedOutput: ['Salam Ali from Karachi'],
    hint: 'Use + to concatenate matn (strings): dikhao("Salam " + naam + " from " + shehar).',
  },
  {
    id: 'ex-grade',
    level: 'Beginner',
    title: 'Even or Odd Checker',
    prompt: 'Check if num % 2 == 0 using agar and warna. For rakho num = 14, print "Juft (Even)".',
    starterCode: 'rakho num = 14\n# TODO: Use agar num % 2 == 0: and warna: to print "Juft (Even)" or "Taaq (Odd)"\n',
    solutionCode: 'rakho num = 14\nagar num % 2 == 0:\n    dikhao("Juft (Even)")\nwarna:\n    dikhao("Taaq (Odd)")\n',
    expectedOutput: ['Juft (Even)'],
    hint: 'Use == for comparison and ":" at the end of agar/warna with 4-space indentation.',
  },
  {
    id: 'ex-loop-sum',
    level: 'Intermediate',
    title: 'Sum 1 to N with har',
    prompt: 'Use har i mein range(1, 11) to compute the sum of 1..10 in rakho total = 0 and print "Total: 55".',
    starterCode: 'rakho total = 0\n# TODO: Loop i from 1 to 10 using har i mein range(1, 11):\n\ndikhao("Total: " + matn(total))\n',
    solutionCode: 'rakho total = 0\nhar i mein range(1, 11):\n    total += i\ndikhao("Total: " + matn(total))\n',
    expectedOutput: ['Total: 55'],
    verificationHarness: 'dikhao(total)\n',
    expectedHarnessOutput: ['Total: 55', '55'],
    hint: 'Inside the har loop, write total += i (or total = total + i), then wrap total in matn(total).',
  },
  {
    id: 'ex-func-max',
    level: 'Intermediate',
    title: 'Maximum of Two Numbers',
    prompt: 'Write kaam bada(a, b) returning the larger number using wapas, then print bada(42, 19).',
    starterCode: 'kaam bada(a, b):\n    # TODO: Return the larger of a and b using agar and wapas\n    wapas b\n\ndikhao(bada(42, 19))\n',
    solutionCode: 'kaam bada(a, b):\n    agar a >= b:\n        wapas a\n    wapas b\n\ndikhao(bada(42, 19))\n',
    expectedOutput: ['42'],
    verificationHarness: 'dikhao(bada(5, 99))\ndikhao(bada(-3, -10))\n',
    expectedHarnessOutput: ['42', '99', '-3'],
    hint: 'Indent the body of kaam and agar by 4 spaces each: agar a >= b: wapas a.',
  },
  {
    id: 'ex-list-filter',
    level: 'Advanced',
    title: 'List Processing (fehrist)',
    prompt: 'Iterate through marks = [35, 78, 49, 92, 60] and print "Pass: <mark>" only for marks >= 50.',
    starterCode: 'rakho marks: fehrist = [35, 78, 49, 92, 60]\n# TODO: Loop har m mein marks: and print "Pass: " + matn(m) when m >= 50\n',
    solutionCode: 'rakho marks: fehrist = [35, 78, 49, 92, 60]\nhar m mein marks:\n    agar m >= 50:\n        dikhao("Pass: " + matn(m))\n',
    expectedOutput: ['Pass: 78', 'Pass: 92', 'Pass: 60'],
    hint: 'har m mein marks iterates directly over each element of the fehrist.',
  },
  {
    id: 'ex-recursion',
    level: 'Advanced',
    title: 'Fibonacci Sequence',
    prompt: 'Implement recursive kaam fib(n) and print the first 7 Fibonacci numbers (0 through 6).',
    starterCode: 'kaam fib(n):\n    # TODO: Base case agar n <= 1: wapas n, otherwise recursive call\n    wapas n\n\nhar i mein range(0, 7):\n    dikhao(fib(i))\n',
    solutionCode: 'kaam fib(n):\n    agar n <= 1:\n        wapas n\n    wapas fib(n - 1) + fib(n - 2)\n\nhar i mein range(0, 7):\n    dikhao(fib(i))\n',
    expectedOutput: ['0', '1', '1', '2', '3', '5', '8'],
    verificationHarness: 'dikhao(fib(8))\n',
    expectedHarnessOutput: ['0', '1', '1', '2', '3', '5', '8', '21'],
    hint: 'Base case: agar n <= 1: wapas n. Recursive step: wapas fib(n - 1) + fib(n - 2).',
  },
];

const KEYWORD_REF = [
  { kw: 'rakho', meaning: 'Declare variable', example: 'rakho x = 10' },
  { kw: 'dikhao', meaning: 'Print output', example: 'dikhao(x)' },
  { kw: 'lo', meaning: 'Read input', example: 'rakho n = lo("Name: ")' },
  { kw: 'agar / warna_agar / warna', meaning: 'If / Else-if / Else', example: 'agar x > 0:' },
  { kw: 'jabtak', meaning: 'While loop', example: 'jabtak x < 5:' },
  { kw: 'har ... mein', meaning: 'For-each loop', example: 'har i mein range(1, 5):' },
  { kw: 'kaam / wapas', meaning: 'Function / Return', example: 'kaam f(a): wapas a' },
  { kw: 'sach / jhoot / khaali', meaning: 'True / False / Null', example: 'rakho ok = sach' },
  { kw: 'aur / ya / nahi', meaning: 'And / Or / Not', example: 'agar a aur nahi b:' },
  { kw: 'shamil', meaning: 'Import module', example: 'shamil mathematics' },
  { kw: 'roko / agla / guzro', meaning: 'Break / Continue / Pass', example: 'roko' },
];

export const LearningCenterPage: React.FC = () => {
  const { setCode, setActivePage } = useStudio();
  const [activeTab, setActiveTab] = useState<'examples' | 'exercises' | 'keywords'>('examples');
  const [search, setSearch] = useState('');
  const [completed, setCompleted] = useState<string[]>([]);
  const [draftCodes, setDraftCodes] = useState<Record<string, string>>(() =>
    Object.fromEntries(EXERCISES.map((ex) => [ex.id, ex.starterCode]))
  );
  const [validatingId, setValidatingId] = useState<string | null>(null);
  const [validationResults, setValidationResults] = useState<
    Record<string, { passed: boolean; message: string; output: string[] }>
  >({});

  const runAndVerifyExercise = async (ex: PracticeExercise) => {
    const userCode = draftCodes[ex.id] ?? ex.starterCode;
    setValidatingId(ex.id);
    try {
      const codeToRun = ex.verificationHarness
        ? `${userCode.trimEnd()}\n${ex.verificationHarness}`
        : userCode;
      const expected = ex.expectedHarnessOutput ?? ex.expectedOutput;

      const res = await compilerService.execute({
        source_code: codeToRun,
        optimization_level: 'O1',
        interactive: false,
      });

      if (!res.compilation_success || !res.success) {
        const diags = compilerService.extractUnifiedDiagnostics(res);
        const errMsg = diags[0]?.message || 'Compilation or runtime error.';
        setValidationResults((prev) => ({
          ...prev,
          [ex.id]: { passed: false, message: `Error: ${errMsg}`, output: res.program_output || [] },
        }));
        return;
      }

      const actual = res.program_output || [];
      const matches =
        actual.length === expected.length &&
        expected.every((expLine, idx) => actual[idx]?.trim() === expLine.trim());

      if (matches) {
        setValidationResults((prev) => ({
          ...prev,
          [ex.id]: {
            passed: true,
            message: 'All behavioral checks passed! Output matches expected result.',
            output: actual.slice(0, ex.expectedOutput.length),
          },
        }));
        if (!completed.includes(ex.id)) {
          await toggleCompleted(ex.id);
        }
      } else {
        setValidationResults((prev) => ({
          ...prev,
          [ex.id]: {
            passed: false,
            message: `Expected [${expected.join(', ')}], got [${actual.join(', ')}]`,
            output: actual,
          },
        }));
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unable to reach compiler backend.';
      setValidationResults((prev) => ({
        ...prev,
        [ex.id]: { passed: false, message: msg, output: [] },
      }));
    } finally {
      setValidatingId(null);
    }
  };

  useEffect(() => {
    compilerService.getLearningProgress().then(setCompleted).catch(() => {});
  }, []);

  const toggleCompleted = async (id: string) => {
    const isDone = completed.includes(id);
    const updated = await compilerService.setLearningProgress(id, !isDone);
    if (updated.length > 0 || isDone) {
      setCompleted(updated);
    } else {
      setCompleted((prev) => (isDone ? prev.filter((x) => x !== id) : [...prev, id]));
    }
  };

  const loadIntoStudio = (code: string) => {
    setCode(code);
    setActivePage('studio');
  };

  const filteredSamples = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return CODE_SAMPLES;
    return CODE_SAMPLES.filter(
      (s) =>
        s.title.toLowerCase().includes(q) ||
        s.category.toLowerCase().includes(q) ||
        s.description.toLowerCase().includes(q)
    );
  }, [search]);

  return (
    <div className="h-full flex flex-col p-5 space-y-5 overflow-y-auto">
      {/* Header */}
      <div className="p-5 rounded-2xl bg-gradient-to-r from-indigo-950/40 via-purple-950/30 to-slate-900 border border-indigo-900/40 shadow-xl flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <GraduationCap className="w-5 h-5 text-indigo-400" />
            <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
              NeuroLang 2.0 Interactive Academy
            </span>
          </div>
          <h2 className="text-xl font-bold text-white">Learning Center &amp; Example Library</h2>
          <p className="text-xs text-slate-300 mt-1">
            21 tested NeuroLang examples, progressive exercises, and a complete Roman Urdu keyword reference.
          </p>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          <div className="px-3 py-2 rounded-xl bg-slate-900/90 border border-slate-800 text-xs flex items-center gap-2">
            <Award className="w-4 h-4 text-emerald-400" />
            <span className="text-slate-300">
              Progress: <strong className="text-emerald-400">{completed.length}</strong> / {EXERCISES.length}
            </span>
          </div>
          <button
            onClick={() => setActivePage('docs')}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white cursor-pointer transition-colors"
          >
            <BookOpen className="w-3.5 h-3.5" />
            <span>Open Full Docs</span>
          </button>
        </div>
      </div>

      {/* Mode Tabs + Search */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-1 bg-slate-900 p-1 rounded-xl border border-slate-800 w-fit">
          {[
            { id: 'examples', label: `Example Library (${CODE_SAMPLES.length})` },
            { id: 'exercises', label: `Practice Exercises (${EXERCISES.length})` },
            { id: 'keywords', label: 'Keyword Reference' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium cursor-pointer transition-colors ${
                activeTab === tab.id
                  ? 'bg-indigo-600 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {activeTab === 'examples' && (
          <div className="relative w-full sm:w-64">
            <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-2.5" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search examples..."
              className="w-full bg-slate-900 text-xs text-slate-200 pl-8 pr-3 py-2 rounded-xl border border-slate-800 focus:border-indigo-500 outline-none"
            />
          </div>
        )}
      </div>

      {/* Tab 1: Examples */}
      {activeTab === 'examples' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredSamples.map((sample) => (
            <div
              key={sample.id}
              className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 hover:border-indigo-500/40 flex flex-col justify-between space-y-3"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/25">
                    {sample.category}
                  </span>
                  <span className="text-[10px] font-mono text-slate-500">{sample.filename}</span>
                </div>
                <h3 className="text-sm font-bold text-white flex items-center gap-1.5">
                  <Code2 className="w-4 h-4 text-cyan-400 shrink-0" />
                  <span>{sample.title}</span>
                </h3>
                <p className="text-xs text-slate-400">{sample.description}</p>
                <pre className="text-[11px] font-mono text-slate-300 bg-slate-950 p-2.5 rounded-lg border border-slate-800 overflow-x-auto max-h-28">
                  {sample.code}
                </pre>
              </div>
              <button
                onClick={() => loadIntoStudio(sample.code)}
                className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold bg-emerald-600/20 hover:bg-emerald-600 text-emerald-300 hover:text-white border border-emerald-500/30 cursor-pointer transition-colors"
              >
                <Play className="w-3.5 h-3.5" />
                <span>Load in Editor</span>
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Tab 2: Exercises */}
      {activeTab === 'exercises' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {EXERCISES.map((ex) => {
            const done = completed.includes(ex.id);
            return (
              <div
                key={ex.id}
                className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 flex flex-col justify-between space-y-3"
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span
                      className={`text-[10px] font-semibold px-2 py-0.5 rounded ${
                        ex.level === 'Beginner'
                          ? 'bg-emerald-500/15 text-emerald-300'
                          : ex.level === 'Intermediate'
                          ? 'bg-amber-500/15 text-amber-300'
                          : 'bg-purple-500/15 text-purple-300'
                      }`}
                    >
                      {ex.level}
                    </span>
                    <button
                      onClick={() => toggleCompleted(ex.id)}
                      className="inline-flex items-center gap-1 text-xs text-slate-300 hover:text-emerald-400 cursor-pointer"
                    >
                      {done ? (
                        <>
                          <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                          <span className="text-emerald-400 font-medium">Completed</span>
                        </>
                      ) : (
                        <>
                          <Circle className="w-4 h-4 text-slate-500" />
                          <span>Mark Done</span>
                        </>
                      )}
                    </button>
                  </div>
                  <h3 className="text-sm font-bold text-white">{ex.title}</h3>
                  <p className="text-xs text-slate-300">{ex.prompt}</p>
                  <p className="text-[11px] text-amber-300/80">Hint: {ex.hint}</p>
                  <div className="text-[11px] font-mono text-slate-400">
                    Expected output: <span className="text-emerald-300">{ex.expectedOutput.join(' | ')}</span>
                  </div>
                  <textarea
                    value={draftCodes[ex.id] ?? ex.starterCode}
                    onChange={(e) =>
                      setDraftCodes((prev) => ({ ...prev, [ex.id]: e.target.value }))
                    }
                    rows={6}
                    spellCheck={false}
                    className="w-full bg-slate-950 text-xs font-mono text-slate-200 p-2.5 rounded-lg border border-slate-800 focus:border-indigo-500 outline-none resize-y"
                  />
                  {validationResults[ex.id] && (
                    <div
                      className={`p-2.5 rounded-lg border text-xs space-y-1 ${
                        validationResults[ex.id].passed
                          ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                          : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
                      }`}
                    >
                      <div className="flex items-center gap-1.5 font-semibold">
                        {validationResults[ex.id].passed ? (
                          <Check className="w-3.5 h-3.5 text-emerald-400" />
                        ) : (
                          <XCircle className="w-3.5 h-3.5 text-rose-400" />
                        )}
                        <span>{validationResults[ex.id].message}</span>
                      </div>
                      {validationResults[ex.id].output.length > 0 && (
                        <div className="font-mono text-[11px] text-slate-300 bg-slate-950/70 px-2 py-1 rounded">
                          Output: {validationResults[ex.id].output.join(' | ')}
                        </div>
                      )}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => runAndVerifyExercise(ex)}
                    disabled={validatingId === ex.id}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white cursor-pointer disabled:opacity-50 transition-colors"
                  >
                    {validatingId === ex.id ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <Play className="w-3.5 h-3.5" />
                    )}
                    <span>{validatingId === ex.id ? 'Checking...' : 'Check Solution'}</span>
                  </button>
                  <button
                    onClick={() =>
                      setDraftCodes((prev) => ({ ...prev, [ex.id]: ex.starterCode }))
                    }
                    title="Reset starter code"
                    className="px-2.5 py-2 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-300 cursor-pointer"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => loadIntoStudio(draftCodes[ex.id] ?? ex.starterCode)}
                    className="px-3 py-2 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white cursor-pointer transition-colors"
                  >
                    Open in Studio
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Tab 3: Keyword Reference */}
      {activeTab === 'keywords' && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-hidden">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950 text-slate-400 uppercase text-[10px] tracking-wider">
              <tr>
                <th className="py-2.5 px-4">NeuroLang Keyword</th>
                <th className="py-2.5 px-4">Meaning</th>
                <th className="py-2.5 px-4">Example</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {KEYWORD_REF.map((row) => (
                <tr key={row.kw} className="hover:bg-slate-800/40">
                  <td className="py-2.5 px-4 font-mono text-indigo-300 font-semibold">{row.kw}</td>
                  <td className="py-2.5 px-4 text-slate-300">{row.meaning}</td>
                  <td className="py-2.5 px-4 font-mono text-emerald-300">{row.example}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
