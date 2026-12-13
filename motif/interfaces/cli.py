"""The command line: `python -m motif vendor <module>` copies Motif's CUE library into a CUE module's cue.mod/pkg."""

from ..library import vendor


def main(argv: list[str]) -> int | str:
    if len(argv) == 2 and argv[0] == "vendor":
        print(vendor(argv[1]))
        return 0
    return "usage: python -m motif vendor <cue-module-directory>"
