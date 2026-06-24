"""
Streamlit Cloud entry point for this monorepo.
Uses exec() with an explicit __file__ so all path resolution inside
apps/streamlit/app.py still works (sys.path insert, CSV lookups, etc.).
"""
import sys
from pathlib import Path

_root     = Path(__file__).parent
_app_path = _root / "apps" / "streamlit" / "app.py"

# Repo root on path so `from core.xxx import ...` works
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

exec(  # noqa: S102
    compile(_app_path.read_text(encoding="utf-8"), str(_app_path), "exec"),
    {"__file__": str(_app_path), "__name__": "__main__"},
)
