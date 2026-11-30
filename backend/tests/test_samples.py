"""Validate every NeuroLang sample program in frontend/src and README.md."""

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pytest

from app.compiler.lexer import Lexer
from app.compiler.parser import Parser
from app.compiler.semantic import SemanticAnalyzer

REPO_ROOT = Path(__file__).resolve().parents[2]

INTENTIONAL_ERROR_DEMOS: Dict[str, str] = {
    "frontend/src/utils/compilerData.ts::syntax_error_demo": "P2016",
}


def _unescape_js_str(s: str) -> str:
    return (
        s.replace("\\n", "\n")
        .replace("\\t", "\t")
        .replace('\\"', '"')
        .replace("\\'", "'")
        .replace("\\\\", "\\")
    )


def _collect_samples() -> List[Tuple[str, str, Optional[Dict[str, str]], Optional[str]]]:
    samples: List[Tuple[str, str, Optional[Dict[str, str]], Optional[str]]] = []

    def add(name: str, code: str, project_files: Optional[Dict[str, str]] = None) -> None:
        samples.append((name, code, project_files, INTENTIONAL_ERROR_DEMOS.get(name)))

    # 1. frontend/src/utils/compilerData.ts
    cd_path = REPO_ROOT / "frontend/src/utils/compilerData.ts"
    cd_text = cd_path.read_text(encoding="utf-8")
    cs_start = cd_text.find("export const CODE_SAMPLES")
    cs_text = cd_text[cs_start:] if cs_start != -1 else cd_text
    for m in re.finditer(r"id:\s*'([^']+)'.*?code:\s*(`(?:[^`\\]|\\.)*`|'(?:[^'\\]|\\.)*')", cs_text, re.S):
        sid = m.group(1)
        code = _unescape_js_str(m.group(2)[1:-1])
        project_files = None
        block_end = cs_text.find("\n  },", m.end())
        block = cs_text[m.start():block_end] if block_end != -1 else cs_text[m.start():]
        if "files:" in block:
            project_files = {}
            for fm in re.finditer(r"'([^']+\.nl)':\s*`([^`]*)`", block, re.S):
                project_files[fm.group(1)] = _unescape_js_str(fm.group(2))
        add(f"frontend/src/utils/compilerData.ts::{sid}", code, project_files)

    # 2. frontend/src/data/neurolangDocs.ts
    nd_path = REPO_ROOT / "frontend/src/data/neurolangDocs.ts"
    nd_text = nd_path.read_text(encoding="utf-8")
    for m in re.finditer(
        r"id:\s*'([^']+)'.*?example:\s*(`(?:[^`\\]|\\.)*`|'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")",
        nd_text,
        re.S,
    ):
        sid = m.group(1)
        code = _unescape_js_str(m.group(2)[1:-1])
        if any(k in code for k in ("rakho ", "kaam ", "dikhao(", "agar ", "jabtak ", "har ", "shamil ")):
            add(f"frontend/src/data/neurolangDocs.ts::{sid}", code)

    # 3. frontend/src/features/learning/LearningCenterPage.tsx
    lc_path = REPO_ROOT / "frontend/src/features/learning/LearningCenterPage.tsx"
    lc_text = lc_path.read_text(encoding="utf-8")
    for m in re.finditer(r"id:\s*'([^']+)'.*?starterCode:\s*'([^']*)'.*?solutionCode:\s*'([^']*)'", lc_text, re.S):
        sid = m.group(1)
        add(f"frontend/src/features/learning/LearningCenterPage.tsx::{sid}.starterCode", _unescape_js_str(m.group(2)))
        add(f"frontend/src/features/learning/LearningCenterPage.tsx::{sid}.solutionCode", _unescape_js_str(m.group(3)))

    # 4. docs/*.md and README.md
    md_files = sorted((REPO_ROOT / "docs").glob("*.md")) + [REPO_ROOT / "README.md"]
    nl_kw_re = re.compile(r"\b(rakho|dikhao|kaam)\b")
    for md_path in md_files:
        md_text = md_path.read_text(encoding="utf-8")
        rel = md_path.relative_to(REPO_ROOT).as_posix()
        for idx, m in enumerate(re.finditer(r"```([^\r\n]*)\r?\n(.*?)```", md_text, re.S), 1):
            lang = m.group(1).strip().lower()
            body = m.group(2)
            if lang in ("neurolang", "nl") or nl_kw_re.search(body):
                if "::=" in body or "<condition>" in body or "<expr>" in body:
                    continue
                add(f"{rel}#block{idx}", body)

    return samples


SAMPLES = _collect_samples()


@pytest.mark.parametrize(
    "sample_name,source,project_files,expected_error",
    SAMPLES,
    ids=[s[0] for s in SAMPLES],
)
def test_frontend_and_readme_sample(sample_name, source, project_files, expected_error):
    toks, lex_errs = Lexer(source).tokenize()
    ast, parse_errs = (None, []) if lex_errs else Parser(toks).parse()
    sem_errs = []
    if ast is not None and not parse_errs:
        sa = SemanticAnalyzer(ast, project_files=project_files, current_file="main.nl")
        sem_errs = [e for e in sa.analyze() if getattr(e, "severity", "error") == "error"]

    all_errors = list(lex_errs) + list(parse_errs) + list(sem_errs)
    if expected_error is not None:
        codes = [getattr(e, "code", None) for e in all_errors]
        assert expected_error in codes, f"{sample_name}: expected {expected_error}, got {codes}"
    else:
        assert not all_errors, f"{sample_name} failed: {all_errors}"
