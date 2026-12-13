"""Motif's CUE library (document, requirements, presentation), shipped as package data.

CUE resolves `github.com/pedro-bitencourt/motif/...` imports from a module's
`cue.mod/pkg/` directory, so an application vendors the library there with
`vendor(module)` (or `python -m motif vendor <module>`) instead of copying it by
hand. The copy always matches the installed package's version.
"""
from __future__ import annotations

import shutil
from pathlib import Path

IMPORT_PATH = "github.com/pedro-bitencourt/motif"


def library() -> Path:
    """The directory holding the library's CUE packages, inside the installed package."""
    return Path(__file__).parent / "library"


def vendor(module: str | Path) -> Path:
    """Copy the library into `<module>/cue.mod/pkg/github.com/pedro-bitencourt/motif`, replacing what is there.

    `module` is the application's CUE module root (the directory holding `cue.mod`).
    Returns the vendored directory.
    """
    module = Path(module)
    if not (module / "cue.mod").is_dir():
        raise FileNotFoundError(f"not a CUE module (no cue.mod): {module}")
    target = module / "cue.mod" / "pkg" / IMPORT_PATH
    if target.is_symlink() or target.is_file():
        target.unlink()
    elif target.exists():
        shutil.rmtree(target)
    shutil.copytree(library(), target, ignore=shutil.ignore_patterns("cue.mod", "*.py", "__pycache__"))
    return target
