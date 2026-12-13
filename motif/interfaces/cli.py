"""The command line, `python -m motif`.

    vendor <module>    copy Motif's CUE library into a CUE module's cue.mod/pkg
    evaluator path     where core looks for the CUE evaluator: MOTIF_CUE_EVALUATOR, else
                       a cache keyed by Motif's version
    evaluator check    make sure it is there and answers: if missing, download this
                       version's release asset, else build it locally (Go required)
    evaluator build    build it from the packaged source with Go, into that path
"""
import os
import platform
import shutil
import subprocess
import urllib.request
from pathlib import Path

from .. import __version__
from ..core import information
from ..library import vendor

SOURCE = Path(information.__file__).parent / "evaluator"
RELEASES = "https://github.com/pedro-bitencourt/motif/releases/download"
USAGE = "usage: python -m motif vendor <cue-module-directory> | evaluator build|check|path"


def asset() -> str | None:
    """This machine's release asset name, if Motif publishes one for it."""
    system = platform.system().lower()
    arch = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "amd64", "amd64": "amd64"}.get(platform.machine().lower())
    return f"motif-cue-{system}-{arch}" if f"{system}-{arch}" in ("darwin-arm64", "linux-amd64") else None


def download(target: Path) -> str | None:
    """Fetch this version's release asset into target; None on success, else why not."""
    if not asset():
        return f"no release asset for {platform.system()} {platform.machine()}"
    url = f"{RELEASES}/v{__version__}/{asset()}"
    try:
        with urllib.request.urlopen(url, timeout=60) as reply:
            data = reply.read()
    except OSError as error:
        return f"could not download {url} ({error})"
    _install(target, lambda partial: partial.write_bytes(data))
    return None


def build(target: Path) -> str | None:
    """Build the packaged evaluator source with Go into target; None on success, else why not."""
    if not shutil.which("go"):
        return "Go is required to build the CUE evaluator (https://go.dev/dl)"
    failed = []
    _install(target, lambda partial: failed.append(subprocess.run(
        ["go", "build", "-trimpath", "-o", str(partial), "."], cwd=SOURCE).returncode))
    return "go build failed (see above)" if failed[0] else None


def _install(target: Path, write) -> None:
    """Write to a sibling and rename, so a half-written evaluator is never at target."""
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    write(partial)
    if partial.exists():
        partial.chmod(0o755)
        os.replace(partial, target)


def answers(path: Path) -> bool:
    """The evaluator answers a trivial question."""
    try:
        reply = subprocess.run([path], input=b'{"op":"concrete","program":"$out: 1","loads":{}}\n',
                               capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return b'"answer":[]' in reply.stdout


def evaluator(command: str) -> int | str:
    path = information.EVALUATOR
    if command == "path":
        print(path)
        return 0
    if command == "build":
        failure = build(path)
    elif path.exists() or "MOTIF_CUE_EVALUATOR" in os.environ:
        failure = None
    else:
        failure = download(path) and build(path)
    if failure or not answers(path):
        return f"motif: CUE evaluator {path}: {failure or 'does not answer a trivial question'}"
    print(path)
    return 0


def main(argv: list[str]) -> int | str:
    if len(argv) == 2 and argv[0] == "vendor":
        print(vendor(argv[1]))
        return 0
    if len(argv) == 2 and argv[0] == "evaluator" and argv[1] in ("build", "check", "path"):
        return evaluator(argv[1])
    return USAGE
