"""P1 repository analysis package.

Turns a set of source files into indexed knowledge: files, functions,
classes, imports and relationships, plus AI summaries and security findings.
"""
from app.services.analysis.runner import run_analysis

__all__ = ["run_analysis"]
