# -*- coding: utf-8 -*-
"""
pyVideoTrans Agent — Clean API Server Entry Point.

Handles:
  1. PySide6 mock (FakeQRunnable runs sync, no real Qt needed)
  2. UTF-8 encoding forced for Windows console
  3. Working directory set to project root
  4. Kill stale processes on port before starting
  5. Rotate server log (delete old log >10MB)
  6. Optional --reset-db flag to clear stale jobs

Usage:
    .venv\\Scripts\\python.exe run_api.py
    .venv\\Scripts\\python.exe run_api.py --reset-db
    .venv\\Scripts\\python.exe run_api.py --port 8765
"""
import sys
import os
import io
import socket
import subprocess

# ====================================================================
# 1. Force UTF-8 encoding (Windows console fix)
# ====================================================================
os.environ['PYTHONIOENCODING'] = 'utf-8'
os.environ['PYTHONUTF8'] = '1'

# Reconfigure stdout/stderr for UTF-8
if sys.platform == 'win32':
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace', line_buffering=True)
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace', line_buffering=True)
    except Exception:
        pass

# ====================================================================
# 2. Set working directory to project root
# ====================================================================
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(PROJECT_ROOT)
sys.path.insert(0, PROJECT_ROOT)

# ====================================================================
# 3. PySide6 mock — provide real-enough classes so videotrans won't crash
# ====================================================================
import unittest.mock
from unittest.mock import MagicMock


class FakeQRunnable:
    """Mock QRunnable that runs synchronously."""
    def __init__(self):
        self._fakes = {}
    def setAutoDelete(self, val):
        pass
    def run(self):
        pass


class FakeQThreadPool:
    """Mock QThreadPool that executes synchronously."""
    _instance = None
    @classmethod
    def globalInstance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    def start(self, runnable):
        runnable.run()


# Build a realistic QtCore mock
_qtcore = MagicMock()
_qtcore.QLocale = MagicMock()
_qtcore.QRunnable = FakeQRunnable
_qtcore.QThreadPool = FakeQThreadPool
_qtcore.Signal = lambda *a, **kw: MagicMock()

sys.modules['PySide6'] = MagicMock()
sys.modules['PySide6.QtCore'] = _qtcore
sys.modules['PySide6.QtWidgets'] = MagicMock()
sys.modules['PySide6.QtGui'] = MagicMock()
os.environ['QT_QPA_PLATFORM'] = 'offscreen'

# ====================================================================
# 4. Register pyvideotrans-agent as a proper Python package
# ====================================================================
import importlib
import importlib.util

AGENT_DIR = os.path.join(PROJECT_ROOT, 'pyvideotrans-agent')
PACKAGE_NAME = 'pyvideotrans_agent'

spec = importlib.util.spec_from_file_location(
    PACKAGE_NAME,
    os.path.join(AGENT_DIR, '__init__.py'),
    submodule_search_locations=[AGENT_DIR]
)
pkg = importlib.util.module_from_spec(spec)
sys.modules[PACKAGE_NAME] = pkg
spec.loader.exec_module(pkg)

# Pre-register submodules
for mod_name in ['config', 'job_manager', 'worker', 'api', 'downloader']:
    full_name = f'{PACKAGE_NAME}.{mod_name}'
    if full_name not in sys.modules:
        try:
            sub_mod = importlib.import_module(f'.{mod_name}', package=PACKAGE_NAME)
            sys.modules[full_name] = sub_mod
        except ImportError as e:
            print(f"[run_api] Warning: Could not import {full_name}: {e}")

# Patch run_in_threadpool to run synchronously (no real Qt thread pool)
try:
    import videotrans.task.simple_runnable_qt
    def _sync_run(func, *args, **kwargs):
        func(*args, **kwargs)
    videotrans.task.simple_runnable_qt.run_in_threadpool = _sync_run
except (ImportError, AttributeError):
    pass


# ====================================================================
# 5. Utility functions
# ====================================================================

def kill_port(port: int):
    """Kill any process occupying the given port (Windows only)."""
    if sys.platform != 'win32':
        return
    try:
        result = subprocess.run(
            ['netstat', '-ano'],
            capture_output=True, text=True, encoding='utf-8', errors='replace',
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        killed_pids = set()
        for line in result.stdout.splitlines():
            if f':{port}' in line and ('LISTENING' in line or 'ESTABLISHED' in line):
                parts = line.strip().split()
                pid = parts[-1]
                if pid.isdigit() and int(pid) != os.getpid() and pid not in killed_pids:
                    print(f"[run_api] Killing stale process on port {port} (PID {pid})")
                    subprocess.run(
                        ['taskkill', '/F', '/PID', pid],
                        capture_output=True,
                        creationflags=subprocess.CREATE_NO_WINDOW
                    )
                    killed_pids.add(pid)
    except Exception as e:
        print(f"[run_api] Warning: Could not check/kill port {port}: {e}")


def kill_orphan_workers():
    """Kill any orphan python processes that may be stuck from previous runs (Bug #4)."""
    if sys.platform != 'win32':
        return
    my_pid = os.getpid()
    my_cmdline = ' '.join(sys.argv).lower()
    try:
        result = subprocess.run(
            ['wmic', 'process', 'where',
             "name='python.exe' and (commandline like '%run_api%' or commandline like '%faster_whisper%')",
             'get', 'processid,commandline'],
            capture_output=True, text=True, encoding='utf-8', errors='replace',
            creationflags=subprocess.CREATE_NO_WINDOW, timeout=10
        )
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line or not line[0].isdigit():
                continue
            pid_str, cmdline = line.split(None, 1) if ' ' in line else (line, '')
            if not pid_str.isdigit():
                continue
            pid = int(pid_str)
            if pid == my_pid:
                continue
            # Skip if it shares our cmdline (sibling run_api instance)
            if my_cmdline and cmdline and my_cmdline in cmdline.lower():
                continue
            print(f"[run_api] Killing orphan worker process PID {pid}")
            subprocess.run(
                ['taskkill', '/F', '/PID', str(pid)],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
    except Exception as e:
        print(f"[run_api] Warning: Could not scan for orphan workers: {e}")


def rotate_logs(log_dir: str, max_size_mb: float = 50.0):
    """Delete any log files exceeding max_size_mb in the logs directory."""
    if not os.path.exists(log_dir):
        return
    for fname in os.listdir(log_dir):
        fpath = os.path.join(log_dir, fname)
        if not fname.endswith('.log') or not os.path.isfile(fpath):
            continue
        size_mb = os.path.getsize(fpath) / (1024 * 1024)
        if size_mb > max_size_mb:
            try:
                os.remove(fpath)
                print(f"[run_api] Deleted oversized log: {fname} ({size_mb:.1f}MB)")
            except OSError as e:
                print(f"[run_api] Warning: Could not delete {fname}: {e}")


def reset_jobs_db():
    """Reset the jobs database by deleting stale/stuck jobs."""
    try:
        from pyvideotrans_agent import job_manager
        job_manager.init_db()
        import sqlite3
        db_path = job_manager._get_db_path()
        conn = sqlite3.connect(db_path, timeout=5)
        # Mark all running/pending jobs as cancelled (they're stale from previous crash)
        conn.execute(
            "UPDATE jobs SET status='cancelled', error_message='Reset on server restart' "
            "WHERE status IN ('running', 'pending')"
        )
        conn.commit()
        count = conn.total_changes
        conn.close()
        if count > 0:
            print(f"[run_api] Reset {count} stale job(s) in database")
    except Exception as e:
        print(f"[run_api] Warning: Could not reset DB: {e}")


def ensure_dirs():
    """Create output and temp directories."""
    for d in ['output', 'tmp', 'tmp/jobs', 'logs']:
        path = os.path.join(PROJECT_ROOT, d)
        os.makedirs(path, exist_ok=True)


# ====================================================================
# 6. Main entry point
# ====================================================================

def main():
    import argparse
    parser = argparse.ArgumentParser(description="pyVideoTrans Agent API Server (clean)")
    parser.add_argument("--host", type=str, default=None, help="Bind host")
    parser.add_argument("--port", type=int, default=None, help="Bind port")
    parser.add_argument("--reset-db", action="store_true", help="Reset stale jobs on startup")
    parser.add_argument("--no-kill-port", action="store_true", help="Don't kill existing process on port")
    args = parser.parse_args()

    # Load config
    from pyvideotrans_agent import config as agent_config
    cfg = agent_config.load_config()
    host = args.host or cfg["api"]["host"]
    port = args.port or cfg["api"]["port"]

    # Ensure directories exist
    ensure_dirs()

    # Rotate oversized logs
    log_dir = os.path.join(PROJECT_ROOT, 'logs')
    rotate_logs(log_dir)

    # Kill stale port
    if not args.no_kill_port:
        kill_port(port)
        # Bug #4: Also kill any orphan worker processes from previous crashes
        kill_orphan_workers()

        # Small delay to ensure ports are released
        import time
        time.sleep(1)

    # Reset stale jobs
    if args.reset_db:
        reset_jobs_db()
    else:
        # Always reset running/pending jobs on startup (they can't survive a restart)
        reset_jobs_db()

    # Initialize videotrans core
    from videotrans.configure import config as vtconfig
    vtconfig.init_run()
    vtconfig.app_cfg.exec_mode = 'cli'
    vtconfig.app_cfg.exit_soft = False

    print(f"""
╔══════════════════════════════════════════════════╗
║        pyVideoTrans Agent API Server             ║
╠══════════════════════════════════════════════════╣
║  Host:  {host:<40s} ║
║  Port:  {port:<40d} ║
║  CWD:   {PROJECT_ROOT[:40]:<40s} ║
║  Docs:  http://{host}:{port}/docs{' ' * max(1, 24 - len(str(port)))}║
╚══════════════════════════════════════════════════╝
""")

    import uvicorn
    uvicorn.run(
        f"{PACKAGE_NAME}.api:app",
        host=host,
        port=port,
        log_level="info",
        access_log=True,
    )


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    try:
        multiprocessing.set_start_method('spawn', force=True)
    except RuntimeError:
        pass
    main()
