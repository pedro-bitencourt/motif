"""Motif for Python: the shared computational core and a thin wrapper over
the `cue` command line.

`motif.core` composes ordinary functions and reads their structure; it
needs only the standard library (see docs/core.md). For the rest, CUE is
the authority. This package runs the CLI, turns its errors into
structured findings, and carries plain-English requirements as data.
"""
from importlib.metadata import PackageNotFoundError, version

from .cue import CueError, Finding, Spec, fmt, load
from .library import library, vendor

try:
    __version__ = version("motif")
except PackageNotFoundError:  # running from a source tree that was never installed
    __version__ = "0+unknown"

__all__ = ["CueError", "Finding", "Spec", "fmt", "library", "load", "vendor", "__version__"]
