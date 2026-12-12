"""Reusable helper to run Connect the Dots on a JSON/JSONL corpus."""

from connect_the_dots.engine import get_demo_corpus, run_pipeline
from connect_the_dots.reports import render_report


def demo_markdown() -> str:
    return render_report(run_pipeline(get_demo_corpus()), fmt="markdown")
