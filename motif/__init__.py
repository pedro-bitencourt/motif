"""Motif for Python: the computational core, the CUE library, and a thin
wrapper over the `cue` command line.

`motif.core` composes, registers and runs ordinary functions, with what is
known about their values as CUE-backed information answered by a native
evaluator (see docs/core.md). `motif.library` ships the CUE library as
package data. `motif.cue` runs the CUE command line for specifications and
turns its errors into structured findings; it stays until core's
information replaces it. The names below are what applications import today.
"""
from importlib.metadata import PackageNotFoundError, version

from .cue import CueError, Finding, Spec, fmt, load
from .library import library, vendor

try:
    __version__ = version("motif")
except PackageNotFoundError:  # running from a source tree that was never installed
    __version__ = "0+unknown"

__all__ = ["CueError", "Finding", "Spec", "fmt", "library", "load", "vendor", "__version__"]
