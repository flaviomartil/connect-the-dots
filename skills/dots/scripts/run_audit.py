"""Reusable helper to run Connect the Dots on a JSON/JSONL corpus."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from connect_the_dots.engine import get_demo_corpus, load_corpus, run_pipeline
from connect_the_dots.reports import render_report


def run_bridge_audit(corpus_path: str | None = None, fmt: str = "markdown") -> str:
    records = load_corpus(corpus_path) if corpus_path else get_demo_corpus()
    passport = run_pipeline(records, seed=42)
    return render_report(passport, fmt=fmt, no_color=True)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    print(run_bridge_audit(arg))
