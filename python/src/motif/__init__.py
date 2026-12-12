"""Motif for Python: a thin wrapper over the `cue` command line.

CUE is the authority. This package runs the CLI, turns its errors into
structured findings, and carries plain-English requirements as data.
"""
from .cue import CueError, Finding, Spec, fmt, load

__all__ = ["CueError", "Finding", "Spec", "fmt", "load"]
