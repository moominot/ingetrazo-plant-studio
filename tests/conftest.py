"""Tests of Plant Studio. The engine needs IngeTrazo's source and PySide6:

    INGETRAZO_SRC=<IngeTrazo source> QT_QPA_PLATFORM=offscreen python -m pytest tests

Without them the engine tests are skipped; params and presets are pure Python.
"""
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
SRC = os.environ.get("INGETRAZO_SRC")
if SRC:
    sys.path.insert(0, SRC)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
