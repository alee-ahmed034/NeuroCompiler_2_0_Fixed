# NeuroCompiler 2.0 — AI-Powered Intelligent Compiler & IDE

[![Tests](https://img.shields.io/badge/tests-134%20passed-emerald)](backend/tests)
[![Python](https://img.shields.io/badge/python-3.14-blue)](backend)
[![React](https://img.shields.io/badge/react-19-cyan)](frontend)
[![TypeScript](https://img.shields.io/badge/typescript-5.9-blue)](frontend)
[![FastAPI](https://img.shields.io/badge/fastapi-0.165-teal)](backend)
[![Vite](https://img.shields.io/badge/vite-8.3-purple)](frontend)

**NeuroCompiler 2.0** is an educational programming language development environment and compiler for **NeuroLang** — a custom Urdu-inspired, Python-style programming language with indentation-based block syntax and 22 Roman Urdu keywords.

---

## What's New in Version 2.0

1. **Custom Programming Language — NeuroLang:**
   - Indentation-based block syntax (4 spaces) with colon declarations.
   - Clean, human-readable syntax without curly braces or mandatory semicolons.
   - 22 Roman Urdu keywords: `rakho`, `dikhao`, `lo`, `agar`, `warna`, `warna_agar`, `jabtak`, `har`, `kaam`, `wapas`, `sach`, `jhoot`, `aur`, `ya`, `nahi`, `shamil`, `roko`, `agla`, `guzro`, `mein`, `khaali`.
   - Data types: `adad` (int), `ashariya` (float), `matn` (string), `bool`, `fehrist` (list), and `khaali` (null).
2. **Accurate Error Detection Engine:**
   - Root-cause syntax diagnostics with zero false-positive "missing semicolon" errors.
   - Missing operators between identifiers (e.g. `rakho result = x y`) accurately diagnosed as `P2016: Missing operator between 'x' and 'y'`.
   - Contextual diagnostics for missing colons (`P2017`), missing indentation (`P2018`), and unexpected indentation (`P2019`).
3. **Professional Multi-File IDE:**
   - Integrated VS Code-style Project Explorer with file tree navigation.
   - Multi-tab code editor with tab switching, closing, and persistence.
   - Custom Monaco Editor language support for NeuroLang with syntax highlighting, keyword autocomplete, and snippets.
   - Multi-file module import system (`shamil`) with circular dependency detection (`S3014`).
4. **Dedicated NeuroLang Documentation:**
   - Built-in interactive documentation covering 37 language topics with quick search and "Try in Compiler Studio" actions.
5. **Interactive Learning Center:**
   - 21 runnable code examples across Beginner, Intermediate, and Advanced categories.
   - Interactive practice challenges with inline code editor, **Check Solution** validation, and progress tracking.
   - Roman Urdu keyword reference table with Urdu scripts and English equivalents.
6. **Interactive Input (`lo()`):**
   - Full pause/resume execution using backend session architecture.
   - Frontend interactive input prompt in the Output panel with Submit and Cancel buttons.
   - Supports string, numeric, empty, multi-sequential inputs, and inputs inside loops and functions.
7. **Enhanced Compiler Visualizer:**
   - Collapsible AST tree explorer with expand/collapse all and source location inspector.
   - Real-time compilation pipeline status bar showing pass/fail per stage.
   - Live Semantics & Symbols tab with scoped variable display and runtime values.
   - All visualizations connected to real backend compiler data.
8. **Compare Lab Elimination:**
   - Completely removed external C/GCC comparison lab to focus purely on the custom NeuroLang language pipeline.

---

## Quick Start

### 1. Backend Setup
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser.

### 3. Run Automated Tests
```bash
python -m pytest backend/tests/test_neurolang2.py backend/tests/test_error_accuracy.py backend/tests/test_input.py -v
```

---

## NeuroLang Code Example

```neurolang
# Multi-file module import
shamil "mathematics"

# Recursive factorial function
kaam factorial(n: adad) -> adad:
    agar n <= 1:
        wapas 1
    wapas n * factorial(n - 1)

# Main script
rakho count = 5
rakho result = factorial(count)
dikhao("Factorial of 5 is:", result)

# List operations
rakho items: fehrist = [10, 20, 30]
items.shamil(40)
har x mein items:
    dikhao("Item:", x)
```

---

## Project Structure

```
cc_project/
├── backend/
│   ├── app/
│   │   ├── compiler/
│   │   │   ├── lexer/         # Indentation & Roman Urdu Lexer
│   │   │   ├── parser/        # Recursive-Descent Contextual Parser
│   │   │   ├── semantic/      # Type Checking & Multi-File Imports
│   │   │   ├── ir/            # Three-Address Code Generator
│   │   │   └── interpreter.py # NeuroLang Execution Engine
│   │   ├── api/v1/endpoints/  # Projects, Files, VM, and AI Endpoints
│   │   └── services/          # Gemini AI Grounded Analysis
│   └── tests/
│       ├── test_neurolang2.py # 107+ NeuroLang Test Cases
│       ├── test_error_accuracy.py
│       └── test_input.py     # 13 Interactive Input Tests
└── frontend/
    └── src/
        ├── features/
        │   ├── studio/        # Multi-File IDE & Project Explorer
        │   ├── docs/          # 37-Topic Language Documentation
        │   ├── learning/      # 21 Examples & Interactive Challenges
        │   └── visualizer/    # 7-Stage Compiler Visualizer
        └── data/
            └── neurolangDocs.ts # Comprehensive Documentation Data
```
