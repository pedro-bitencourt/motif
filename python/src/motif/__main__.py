"""python -m motif vendor <module>: copy Motif's CUE library into a CUE module's cue.mod/pkg."""
import sys

from .library import vendor

if len(sys.argv) == 3 and sys.argv[1] == "vendor":
    print(vendor(sys.argv[2]))
else:
    sys.exit("usage: python -m motif vendor <cue-module-directory>")
