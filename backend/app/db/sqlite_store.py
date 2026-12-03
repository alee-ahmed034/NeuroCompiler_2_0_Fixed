"""Lightweight, zero-external-dependency SQLite persistence layer for NeuroCompiler history and sessions."""

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

_DEFAULT_DB_PATH = (
    "/tmp/neurocompiler.db"
    if os.environ.get("VERCEL")
    else os.path.join(os.path.dirname(__file__), "..", "..", "neurocompiler.db")
)
DB_FILE = os.environ.get("NEUROCOMPILER_DB_PATH", _DEFAULT_DB_PATH)


@contextmanager
def _get_connection():
    """Yield a connection that commits on success, rolls back on error, and is ALWAYS closed.

    (`with sqlite3.connect(...) as conn` only manages the transaction - it never closes.)
    Also turns on foreign keys: SQLite ignores FOREIGN KEY / ON DELETE CASCADE unless asked.
    """
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Initialize database tables using standard sqlite3."""
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS compilation_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                source_code TEXT NOT NULL,
                optimization_level TEXT DEFAULT 'O1',
                compilation_success INTEGER NOT NULL,
                execution_status TEXT DEFAULT 'unknown',
                execution_time_ms REAL DEFAULT 0.0,
                step_count INTEGER DEFAULT 0,
                program_output TEXT DEFAULT '[]',
                output_text TEXT DEFAULT '',
                diagnostic_count INTEGER DEFAULT 0,
                diagnostics TEXT DEFAULT '[]'
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ai_debug_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                source_code TEXT NOT NULL,
                diagnostic_code TEXT,
                diagnostic_stage TEXT DEFAULT 'semantic',
                diagnostic_message TEXT DEFAULT '',
                diagnostic_line INTEGER,
                diagnostic_column INTEGER,
                explanation TEXT DEFAULT '',
                root_cause TEXT DEFAULT '',
                suggested_fix TEXT DEFAULT '',
                suggested_code TEXT,
                confidence TEXT DEFAULT 'medium',
                status TEXT DEFAULT 'pending',
                applied_at TEXT,
                verified_at TEXT,
                verification_passed INTEGER,
                verification_diagnostics TEXT DEFAULT '[]'
            )
        """)
        cursor.execute("DROP TABLE IF EXISTS comparison_history")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS project_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                path TEXT NOT NULL,
                content TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL,
                UNIQUE(project_id, path),
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS learning_progress (
                topic_id TEXT PRIMARY KEY,
                completed INTEGER NOT NULL DEFAULT 1,
                completed_at TEXT NOT NULL
            )
        """)
        conn.commit()
        _seed_default_project(conn)


def _seed_default_project(conn: sqlite3.Connection) -> None:
    """Ensure a starter multi-file NeuroLang 2.0 project exists on first launch."""
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM projects")
    if (cursor.fetchone()[0] or 0) > 0:
        return
    now = datetime.now(timezone.utc).isoformat()
    cursor.execute(
        "INSERT INTO projects (name, description, created_at, updated_at) VALUES (?, ?, ?, ?)",
        ("MyProject", "Starter multi-file NeuroLang 2.0 project", now, now),
    )
    project_id = cursor.lastrowid
    starter_files = {
        "main.nl": (
            "# NeuroLang 2.0 Multi-File Entry Point\n"
            "shamil mathematics\n"
            "shamil helpers\n\n"
            "rakho naam: matn = \"Ali\"\n"
            "helpers.khush_aamdeed(naam)\n\n"
            "rakho result = mathematics.jama(10, 20)\n"
            "dikhao(\"10 + 20 = \" + matn(result))\n\n"
            "rakho squ = mathematics.murabba(5)\n"
            "dikhao(\"5 ka murabba = \" + matn(squ))\n"
        ),
        "variables.nl": (
            "# NeuroLang Data Types & Inference\n"
            "rakho age: adad = 20\n"
            "rakho price: ashariya = 99.5\n"
            "rakho naam: matn = \"Sara\"\n"
            "rakho active: bool = sach\n"
            "rakho numbers: fehrist = [10, 20, 30, 40]\n\n"
            "dikhao(naam)\n"
            "dikhao(age)\n"
            "dikhao(numbers)\n"
        ),
        "functions.nl": (
            "# Functions & Loops in NeuroLang\n"
            "kaam factorial(n):\n"
            "    agar n <= 1:\n"
            "        wapas 1\n"
            "    wapas n * factorial(n - 1)\n\n"
            "har i mein range(1, 6):\n"
            "    dikhao(factorial(i))\n"
        ),
        "calculations.nl": (
            "# Grade Calculator Example\n"
            "rakho marks = 85\n\n"
            "agar marks >= 90:\n"
            "    dikhao(\"A Grade\")\n"
            "warna_agar marks >= 80:\n"
            "    dikhao(\"B Grade\")\n"
            "warna:\n"
            "    dikhao(\"Needs Improvement\")\n"
        ),
        "modules/mathematics.nl": (
            "# Math Module\n"
            "kaam jama(a, b):\n"
            "    wapas a + b\n\n"
            "kaam tafreeq(a, b):\n"
            "    wapas a - b\n\n"
            "kaam murabba(n):\n"
            "    wapas n * n\n"
        ),
        "modules/helpers.nl": (
            "# Helper Utilities Module\n"
            "kaam khush_aamdeed(naam):\n"
            "    dikhao(\"Khush aamdeed \" + naam + \"!\")\n"
        ),
    }
    for path, content in starter_files.items():
        cursor.execute(
            "INSERT INTO project_files (project_id, path, content, updated_at) VALUES (?, ?, ?, ?)",
            (project_id, path, content, now),
        )
    conn.commit()


# Initialize on import
init_db()


def record_compilation(
    source_code: str,
    optimization_level: str,
    compilation_success: bool,
    execution_status: str,
    execution_time_ms: float,
    step_count: int,
    program_output: List[str],
    output_text: str,
    diagnostic_count: int,
    diagnostics: List[Dict[str, Any]],
) -> Dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO compilation_sessions (
                timestamp, source_code, optimization_level, compilation_success,
                execution_status, execution_time_ms, step_count, program_output,
                output_text, diagnostic_count, diagnostics
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now,
                source_code,
                optimization_level,
                1 if compilation_success else 0,
                execution_status,
                execution_time_ms,
                step_count,
                json.dumps(program_output),
                output_text,
                diagnostic_count,
                json.dumps(diagnostics),
            ),
        )
        row_id = cursor.lastrowid
        conn.commit()
        return get_compilation_by_id(row_id)


def get_compilation_by_id(session_id: int) -> Optional[Dict[str, Any]]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM compilation_sessions WHERE id = ?", (session_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return _format_compilation_row(row)


def list_compilations(limit: int = 20, success: Optional[bool] = None) -> List[Dict[str, Any]]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        if success is not None:
            cursor.execute(
                "SELECT * FROM compilation_sessions WHERE compilation_success = ? ORDER BY id DESC LIMIT ?",
                (1 if success else 0, limit),
            )
        else:
            cursor.execute(
                "SELECT * FROM compilation_sessions ORDER BY id DESC LIMIT ?",
                (limit,),
            )
        rows = cursor.fetchall()
        return [_format_compilation_row(r) for r in rows]


def _format_compilation_row(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "timestamp": row["timestamp"],
        "source_code": row["source_code"],
        "optimization_level": row["optimization_level"],
        "compilation_success": bool(row["compilation_success"]),
        "execution_status": row["execution_status"],
        "execution_time_ms": row["execution_time_ms"],
        "step_count": row["step_count"],
        "program_output": json.loads(row["program_output"]),
        "output_text": row["output_text"],
        "diagnostic_count": row["diagnostic_count"],
        "diagnostics": json.loads(row["diagnostics"]),
    }


def record_ai_session(
    source_code: str,
    diagnostic_code: str,
    diagnostic_stage: str,
    diagnostic_message: str,
    diagnostic_line: Optional[int],
    diagnostic_column: Optional[int],
    explanation: str,
    root_cause: str,
    suggested_fix: str,
    suggested_code: Optional[str],
    confidence: str,
) -> Dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO ai_debug_sessions (
                timestamp, source_code, diagnostic_code, diagnostic_stage,
                diagnostic_message, diagnostic_line, diagnostic_column,
                explanation, root_cause, suggested_fix, suggested_code,
                confidence, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
            """,
            (
                now,
                source_code,
                diagnostic_code,
                diagnostic_stage,
                diagnostic_message,
                diagnostic_line,
                diagnostic_column,
                explanation,
                root_cause,
                suggested_fix,
                suggested_code,
                confidence,
            ),
        )
        row_id = cursor.lastrowid
        conn.commit()
        return get_ai_session_by_id(row_id)


def get_ai_session_by_id(session_id: int) -> Optional[Dict[str, Any]]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM ai_debug_sessions WHERE id = ?", (session_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return _format_ai_session_row(row)


def list_ai_sessions(
    limit: int = 30,
    status_filter: Optional[str] = None,
    stage: Optional[str] = None,
) -> List[Dict[str, Any]]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM ai_debug_sessions WHERE 1=1"
        params = []
        if status_filter:
            query += " AND status = ?"
            params.append(status_filter)
        if stage:
            query += " AND diagnostic_stage = ?"
            params.append(stage)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        return [_format_ai_session_row(r) for r in rows]


def update_ai_session_status(
    session_id: int,
    status: str,
    verification_passed: Optional[bool] = None,
    verification_diagnostics: Optional[List[Dict[str, Any]]] = None,
) -> Optional[Dict[str, Any]]:
    now = datetime.now(timezone.utc).isoformat()
    with _get_connection() as conn:
        cursor = conn.cursor()
        if status == "accepted":
            cursor.execute(
                "UPDATE ai_debug_sessions SET status = ?, applied_at = ? WHERE id = ?",
                (status, now, session_id),
            )
        elif status in ("verified", "verification_failed"):
            diag_json = json.dumps(verification_diagnostics or [])
            cursor.execute(
                """
                UPDATE ai_debug_sessions
                SET status = ?, verified_at = ?, verification_passed = ?, verification_diagnostics = ?
                WHERE id = ?
                """,
                (status, now, 1 if verification_passed else 0, diag_json, session_id),
            )
        else:
            cursor.execute(
                "UPDATE ai_debug_sessions SET status = ? WHERE id = ?",
                (status, session_id),
            )
        conn.commit()
        return get_ai_session_by_id(session_id)


def _format_ai_session_row(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "timestamp": row["timestamp"],
        "source_code": row["source_code"],
        "diagnostic_code": row["diagnostic_code"],
        "diagnostic_stage": row["diagnostic_stage"],
        "diagnostic_message": row["diagnostic_message"],
        "diagnostic_line": row["diagnostic_line"],
        "diagnostic_column": row["diagnostic_column"],
        "explanation": row["explanation"],
        "root_cause": row["root_cause"],
        "suggested_fix": row["suggested_fix"],
        "suggested_code": row["suggested_code"],
        "confidence": row["confidence"],
        "status": row["status"],
        "applied_at": row["applied_at"],
        "verified_at": row["verified_at"],
        "verification_passed": bool(row["verification_passed"]) if row["verification_passed"] is not None else None,
        "verification_diagnostics": json.loads(row["verification_diagnostics"]) if row["verification_diagnostics"] else [],
    }


def compute_dashboard_stats() -> Dict[str, Any]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*), SUM(compilation_success) FROM compilation_sessions")
        c_row = cursor.fetchone()
        total_comps = c_row[0] or 0
        success_comps = c_row[1] or 0
        failed_comps = total_comps - success_comps
        success_rate = round((success_comps / total_comps * 100), 1) if total_comps > 0 else 0.0

        cursor.execute("SELECT COUNT(*) FROM ai_debug_sessions")
        total_ai = cursor.fetchone()[0] or 0

        cursor.execute("SELECT COUNT(*) FROM ai_debug_sessions WHERE status = 'verified'")
        verified_fixes = cursor.fetchone()[0] or 0

        cursor.execute("SELECT COUNT(*) FROM ai_debug_sessions WHERE status = 'rejected'")
        rejected_fixes = cursor.fetchone()[0] or 0

        cursor.execute("SELECT COUNT(*) FROM ai_debug_sessions WHERE status IN ('accepted', 'verified')")
        accepted_or_verified = cursor.fetchone()[0] or 0
        acceptance_rate = round((accepted_or_verified / total_ai * 100), 1) if total_ai > 0 else 0.0

    recent_comps = list_compilations(limit=5)
    recent_ai = list_ai_sessions(limit=5)

    return {
        "total_compilations": total_comps,
        "successful_compilations": success_comps,
        "failed_compilations": failed_comps,
        "success_rate_percent": success_rate,
        "total_ai_sessions": total_ai,
        "verified_fixes": verified_fixes,
        "rejected_fixes": rejected_fixes,
        "fix_acceptance_rate_percent": acceptance_rate,
        "recent_compilations": recent_comps,
        "recent_ai_sessions": recent_ai,
    }


# -----------------------------------------------------------------------------
# Multi-File Project & Learning Progress Persistence
# -----------------------------------------------------------------------------

def list_projects() -> List[Dict[str, Any]]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id, p.name, p.description, p.created_at, p.updated_at, COUNT(f.id) as file_count
            FROM projects p
            LEFT JOIN project_files f ON f.project_id = p.id
            GROUP BY p.id
            ORDER BY p.updated_at DESC
        """)
        return [dict(r) for r in cursor.fetchall()]


def get_project(project_id: int) -> Optional[Dict[str, Any]]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
        proj = cursor.fetchone()
        if not proj:
            return None
        cursor.execute(
            "SELECT id, project_id, path, content, updated_at FROM project_files WHERE project_id = ? ORDER BY path ASC",
            (project_id,),
        )
        files = [dict(r) for r in cursor.fetchall()]
        result = dict(proj)
        result["files"] = files
        return result


def create_project(name: str, description: str = "", files: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    initial_files = files or {
        "main.nl": "# New NeuroLang Project\nrakho paigham = \"Assalam-o-Alaikum NeuroLang!\"\ndikhao(paigham)\n"
    }
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO projects (name, description, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (name, description, now, now),
        )
        project_id = cursor.lastrowid
        for path, content in initial_files.items():
            cursor.execute(
                "INSERT INTO project_files (project_id, path, content, updated_at) VALUES (?, ?, ?, ?)",
                (project_id, path, content, now),
            )
        conn.commit()
    return get_project(project_id)  # type: ignore[return-value]


def upsert_project_file(project_id: int, path: str, content: str) -> Dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO project_files (project_id, path, content, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(project_id, path) DO UPDATE SET content = excluded.content, updated_at = excluded.updated_at
            """,
            (project_id, path, content, now),
        )
        cursor.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now, project_id))
        conn.commit()
        cursor.execute("SELECT * FROM project_files WHERE project_id = ? AND path = ?", (project_id, path))
        return dict(cursor.fetchone())


def rename_project_file(project_id: int, old_path: str, new_path: str) -> Optional[Dict[str, Any]]:
    now = datetime.now(timezone.utc).isoformat()
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE project_files SET path = ?, updated_at = ? WHERE project_id = ? AND path = ?",
            (new_path, now, project_id, old_path),
        )
        cursor.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now, project_id))
        conn.commit()
        cursor.execute("SELECT * FROM project_files WHERE project_id = ? AND path = ?", (project_id, new_path))
        row = cursor.fetchone()
        return dict(row) if row else None


def delete_project_file(project_id: int, path: str) -> bool:
    now = datetime.now(timezone.utc).isoformat()
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM project_files WHERE project_id = ? AND path = ?", (project_id, path))
        deleted = cursor.rowcount > 0
        if deleted:
            cursor.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now, project_id))
        conn.commit()
        return deleted


def get_learning_progress() -> List[str]:
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT topic_id FROM learning_progress WHERE completed = 1")
        return [r[0] for r in cursor.fetchall()]


def set_learning_topic_completed(topic_id: str, completed: bool = True) -> List[str]:
    now = datetime.now(timezone.utc).isoformat()
    with _get_connection() as conn:
        cursor = conn.cursor()
        if completed:
            cursor.execute(
                "INSERT OR REPLACE INTO learning_progress (topic_id, completed, completed_at) VALUES (?, 1, ?)",
                (topic_id, now),
            )
        else:
            cursor.execute("DELETE FROM learning_progress WHERE topic_id = ?", (topic_id,))
        conn.commit()
    return get_learning_progress()
