#!/usr/bin/env python3
"""Root-level launcher for pipeline/publish_drafts.py, so `python3 publish_drafts.py [--mode auto|draft] [--no-build]` works from the repo root.
All logic lives in pipeline/publish_drafts.py; this file only forwards the command line to it."""
import runpy
import sys
from pathlib import Path

TARGET = Path(__file__).resolve().parent / "pipeline" / "publish_drafts.py"
if not TARGET.is_file():
    sys.exit(f"Missing {TARGET}. Keep the pipeline/ folder at the repository root.")
runpy.run_path(str(TARGET), run_name="__main__")
