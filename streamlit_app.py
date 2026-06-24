"""
Streamlit Cloud entry point for this monorepo.
Streamlit Cloud looks for streamlit_app.py at the repo root by default.
This file loads apps/streamlit/app.py with correct __file__ resolution
so all sys.path and data-file lookups inside app.py still work.
"""
import sys
import importlib.util
from pathlib import Path

_root = Path(__file__).parent
sys.path.insert(0, str(_root))

spec = importlib.util.spec_from_file_location(
    "comp_streamlit_app",
    str(_root / "apps" / "streamlit" / "app.py"),
)
mod = importlib.util.module_from_spec(spec)   # type: ignore[arg-type]
spec.loader.exec_module(mod)                  # type: ignore[union-attr]
